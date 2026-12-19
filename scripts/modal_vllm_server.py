"""Modal A100-80GB vLLM OpenAI-compatible server for v2 open-model calibration."""
import os
import subprocess
import modal

MODEL_ID = os.environ.get("QI_MODAL_MODEL_ID", "Qwen/Qwen3-8B")

vllm_image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install(
        "vllm==0.8.5.post1",
        "transformers==4.51.3",
        "huggingface-hub==0.36.2",
        "hf-transfer",
    )
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1"})
)

hf_cache = modal.Volume.from_name("qi-hf-cache", create_if_missing=True)
vllm_secret = modal.Secret.from_name("qi-vllm-key")

app = modal.App("qi-vllm-eval")


@app.function(
    image=vllm_image,
    gpu="A100-80GB",
    volumes={"/root/.cache/huggingface": hf_cache},
    secrets=[vllm_secret],
    scaledown_window=300,
    timeout=3600,
)
@modal.concurrent(max_inputs=64)
@modal.web_server(port=8000, startup_timeout=900)
def serve():
    import torch
    import transformers
    import vllm

    gpu_info = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
        text=True,
    ).strip()
    model_id = os.environ.get("QI_MODAL_MODEL_ID", "Qwen/Qwen3-8B")
    print(
        f"QI_ENV_META gpu={gpu_info} cuda={torch.version.cuda} torch={torch.__version__} "
        f"vllm={vllm.__version__} transformers={transformers.__version__} model={model_id}",
        flush=True,
    )
    key = os.environ["QI_VLLM_API_KEY"]
    cmd = [
        "vllm",
        "serve",
        model_id,
        "--host",
        "0.0.0.0",
        "--port",
        "8000",
        "--api-key",
        key,
        "--max-model-len",
        "32768",
        "--max-num-seqs",
        "32",
        "--gpu-memory-utilization",
        "0.94",
        "--enable-auto-tool-choice",
        "--tool-call-parser",
        "hermes",
        "--dtype",
        "bfloat16",
    ]
    subprocess.Popen(cmd)
