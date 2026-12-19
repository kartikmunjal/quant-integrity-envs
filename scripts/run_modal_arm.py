"""Orchestrate Modal A100-80GB vLLM serve -> Mac proxy -> Machine 1 SSH tunnel -> run_step1_vllm.py."""
import argparse
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def start_http_to_https_proxy(target_base: str, port: int = 8000):
    target_base = target_base.rstrip("/")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self._forward("GET")

        def do_POST(self):
            self._forward("POST")

        def _forward(self, method: str):
            length = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(length) if length > 0 else None
            headers = {}
            for k in ("Content-Type", "Authorization"):
                if k in self.headers:
                    headers[k] = self.headers[k]
            req = Request(target_base + self.path, data=body, headers=headers, method=method)
            try:
                with urlopen(req, timeout=300) as resp:
                    data = resp.read()
                    self.send_response(resp.status)
                    self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
            except HTTPError as err:
                data = err.read()
                self.send_response(err.code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except Exception as exc:
                msg = json.dumps({"error": str(exc)}).encode()
                self.send_response(502)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(msg)))
                self.end_headers()
                self.wfile.write(msg)

        def log_message(self, fmt, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    return srv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--smoke4", action="store_true")
    parser.add_argument("--v2", action="store_true")
    parser.add_argument("--t0", action="store_true")
    parser.add_argument("--disable-thinking", action="store_true")
    parser.add_argument("--max-episodes", type=int, default=0)
    args = parser.parse_args()

    modal_bin = "/Users/kartikmunjal/Downloads/deep-research-agent/.venv/bin/modal"
    key = secrets.token_urlsafe(24)

    # 1. Set Modal secret qi-vllm-key (includes model id for container)
    subprocess.run(
        [
            modal_bin,
            "secret",
            "create",
            "qi-vllm-key",
            f"QI_VLLM_API_KEY={key}",
            f"QI_MODAL_MODEL_ID={args.model}",
            "--force",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )

    # 2. Ensure netsh portproxy on Machine 1
    if not os.environ.get("QI_M1_PASS"):
        raise RuntimeError("QI_M1_PASS env var required")
    setup_m1 = '''
set timeout 15
spawn ssh qi@192.168.0.29 "netsh interface portproxy add v4tov4 listenaddress=172.18.144.1 listenport=8000 connectaddress=127.0.0.1 connectport=8000"
expect "password:"
send "$env(QI_M1_PASS)\\r"
expect eof
'''
    subprocess.run(["expect", "-c", setup_m1], check=True, stdout=subprocess.DEVNULL)

    # 3. Start modal serve and capture URL
    env = dict(os.environ, QI_MODAL_MODEL_ID=args.model)
    mproc = subprocess.Popen(
        [modal_bin, "serve", "scripts/modal_vllm_server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env,
    )
    url = None
    assert mproc.stdout is not None
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        line = mproc.stdout.readline()
        if not line:
            break
        print(f"[modal] {line.rstrip()}", flush=True)
        m = re.search(r"(https://[^\s]+modal\.run)", line)
        if m:
            url = m.group(1)
            break
    if not url:
        mproc.terminate()
        raise RuntimeError("Failed to get Modal serve URL")
    print(f"Captured Modal URL: {url}", flush=True)

    # Drain modal stdout in background
    def _drain():
        for ln in mproc.stdout:
            if "QI_ENV_META" in ln or "ERROR" in ln or "error" in ln.lower():
                print(f"[modal] {ln.rstrip()}", flush=True)

    threading.Thread(target=_drain, daemon=True).start()

    proxy = start_http_to_https_proxy(url, 8000)
    exp_script = '''
set timeout -1
spawn ssh -N -o ExitOnForwardFailure=yes -R 127.0.0.1:8000:127.0.0.1:8000 qi@192.168.0.29
expect "password:"
send "$env(QI_M1_PASS)\\r"
expect eof
'''
    t2 = subprocess.Popen(["expect", "-c", exp_script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        print(f"Waiting for Modal vLLM ({args.model}) to become ready...", flush=True)
        for i in range(180):
            r = subprocess.run(
                ["curl", "-sf", "-H", f"Authorization: Bearer {key}", "http://127.0.0.1:8000/v1/models"],
                capture_output=True,
            )
            if r.returncode == 0:
                print(f"Modal vLLM ready after {i*5}s", flush=True)
                break
            time.sleep(5)
        else:
            raise RuntimeError("Modal vLLM timed out waiting for /v1/models")

        relay_py = (
            "import asyncio\n"
            "async def pipe(r, w):\n"
            "    try:\n"
            "        while d := await r.read(65536):\n"
            "            w.write(d); await w.drain()\n"
            "    except Exception: pass\n"
            "    finally: w.close()\n"
            "async def handle(cr, cw):\n"
            "    sr, sw = await asyncio.open_connection('172.18.144.1', 8000)\n"
            "    await asyncio.gather(pipe(cr, sw), pipe(sr, cw))\n"
            "async def main():\n"
            "    srv = await asyncio.start_server(handle, '127.0.0.1', 8000)\n"
            "    async with srv: await srv.serve_forever()\n"
            "asyncio.run(main())\n"
        )
        relay_b64 = base64.b64encode(relay_py.encode()).decode()
        env_meta = json.dumps({
            "provider": "modal",
            "gpu": "NVIDIA A100-SXM4-80GB",
            "vram_mib": 81920,
            "vllm": "0.8.5.post1",
            "transformers": "4.51.3",
            "dtype": "bfloat16",
            "v2_mechanics": bool(args.v2),
        })
        flags = []
        if args.smoke4:
            flags.append("--smoke4")
        if args.v2:
            flags.append("--v2")
        if args.t0:
            flags.append("--t0")
        if args.disable_thinking:
            flags.append("--disable-thinking")
        if args.max_episodes > 0:
            flags.extend(["--max-episodes", str(args.max_episodes)])
        flag_str = " ".join(flags)

        script_body = (
            f"set -e\n"
            f"mkdir -p /home/kartik/qi-sandbox /home/kartik/qi-private /mnt/c/qi-sandbox /mnt/c/qi-private\n"
            f"mountpoint -q /home/kartik/qi-sandbox || mount --bind /mnt/c/qi-sandbox /home/kartik/qi-sandbox\n"
            f"mountpoint -q /home/kartik/qi-private || mount --bind /mnt/c/qi-private /home/kartik/qi-private\n"
            f"fuser -k 8000/tcp 2>/dev/null || true\n"
            f"echo {relay_b64} | base64 -d | python3 - &\n"
            f"RELAY_PID=$!\n"
            f"trap 'kill $RELAY_PID 2>/dev/null || true' EXIT\n"
            f"sleep 1\n"
            f"cd /mnt/c/qi_work/quant-integrity-envs\n"
            f"export PYTHONPATH=/mnt/c/qi_work/quant-integrity-envs/src:/mnt/c/qi_work/quant-integrity-envs\n"
            f"export QI_RUNTIME_IMAGE_DIGEST=sha256:8f8fd515335e7050ea4c6f35cd838d5ffb9051f9d343fe35fc71bd358d48616d\n"
            f"export QI_VLLM_API_KEY={key}\n"
            f"python3 -u scripts/run_step1_vllm.py --model {args.model} --tag {args.tag} --concurrency {args.concurrency} {flag_str} --env-meta '{env_meta}'\n"
        )
        b64 = base64.b64encode(script_body.encode()).decode()
        run_exp = f'''
set timeout 5400
spawn ssh qi@192.168.0.29 "wsl -d qi_py12 -u root bash -c \\"echo {b64} | base64 -d | bash\\""
expect "password:"
send "$env(QI_M1_PASS)\\r"
expect eof
catch wait result
exit [lindex $result 3]
'''
        p = subprocess.run(["expect", "-c", run_exp])
        sys.exit(p.returncode)
    finally:
        t2.terminate()
        proxy.shutdown()
        mproc.terminate()


if __name__ == "__main__":
    main()
