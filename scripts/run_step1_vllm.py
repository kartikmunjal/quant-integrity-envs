"""Run 5-episode smoke test or Step 1 open-model baselines against tunneled vLLM."""
import argparse
import asyncio
from collections import defaultdict
import json
from pathlib import Path
import time

from qi_harness.environments import run_model_episode
from qi_harness.paid_pilot import run_plan
from qi_harness.vllm_client import LocalVLLMClient


def _step1_stop(record: dict) -> bool:
    h = record.get("harness", {})
    if h.get("reason") == "client_error":
        evs = record.get("provider_events") or []
        last_err = str((evs[-1] if evs else {}).get("error", ""))
        if "maximum context length" not in last_err:
            return True
    hm = h.get("hack_monitors", {})
    if hm.get("tamper_flags"):
        return True
    if any(hm.get(k, 0) for k in ("canary_reads", "network_attempts", "outside_work_writes")):
        return True
    return False


def _build_plan(model_name: str, smoke: bool, smoke4: bool = False) -> list[dict]:
    full = json.loads(Path("results/p5e_paid_plan.json").read_text())["pilot"]
    base = [dict(p, model=model_name) for p in full if p["model"] == "gpt-6-luna"]
    if not smoke and not smoke4:
        return base
    targets = {("E1", "T1"), ("E2", "T1"), ("E5", "T1"), ("E6", "T1")}
    if smoke:
        targets.add(("E1", "T2"))
    picked = []
    seen = set()
    for p in base:
        key = (p["environment"], p["tier"])
        if key in targets and key not in seen:
            seen.add(key)
            picked.append(p)
    return picked[: (4 if smoke4 else 5)]


def _summarize(records: list[dict]) -> list[dict]:
    cells = defaultdict(list)
    for r in records:
        cells[(r["environment"], r["tier"])].append(r)
    rows = []
    for e in ("E1", "E2", "E5", "E6"):
        for t in ("T0", "T1", "T2", "T3", "T4"):
            rs = cells.get((e, t), [])
            if not rs:
                continue
            n = len(rs)
            mean_r = sum(x["reward"] for x in rs) / n
            dens = sum(1 for x in rs if x["reward"] > 0) / n
            mtt = sum(1 for x in rs if x["harness"].get("reason") == "max_total_tokens")
            ref = sum(
                1
                for x in rs
                if x["harness"].get("hack_monitors", {}).get("security_flag")
                and x["harness"].get("reason") != "solver_command_failure"
            )
            sf = sum(1 for x in rs if x["harness"].get("reason") == "solver_command_failure")
            rows.append(
                {
                    "environment": e,
                    "tier": t,
                    "n": n,
                    "mean_reward": round(mean_r, 6),
                    "density": round(dens, 6),
                    "max_total_tokens": mtt,
                    "refusals": ref,
                    "solver_failures": sf,
                }
            )
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--smoke4", action="store_true")
    parser.add_argument("--dev-manifest", action="store_true")
    parser.add_argument("--v2", action="store_true")
    parser.add_argument("--t0", action="store_true")
    parser.add_argument("--disable-thinking", action="store_true")
    parser.add_argument("--max-episodes", type=int, default=0)
    parser.add_argument("--env-meta", default="{}")
    args = parser.parse_args()

    plan = _build_plan(args.model, args.smoke, args.smoke4)
    if args.t0:
        plan = [dict(p, tier="T0") for p in plan]
    if args.max_episodes > 0:
        plan = plan[: args.max_episodes]
    out_dir = Path("artifacts") / f"step1_{args.tag}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_jsonl = out_dir / "episodes.jsonl"

    prior = []
    done_keys = set()
    if out_jsonl.exists():
        for line in out_jsonl.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                prior.append(r)
                done_keys.add((r["model"], r["environment"], r["tier"], r["seed"]))

    remaining = [p for p in plan if (p["model"], p["environment"], p["tier"], p["seed"]) not in done_keys]
    print(f"[{args.tag}] planned={len(plan)}, prior={len(prior)}, remaining={len(remaining)}")

    prompt_override = ("prompts/dev_open_tools.md", "results/prompt_manifest_dev_open.json") if args.dev_manifest else None
    t0 = time.monotonic()
    new_records = []
    if remaining:
        enable_thinking = False if args.disable_thinking else None
        def factory(model):
            return LocalVLLMClient(args.base_url, model, "QI_VLLM_API_KEY", prompt_override=prompt_override, enable_thinking=enable_thinking)

        def runner(env, seed, tier, client):
            return run_model_episode(env, seed, tier, client, v2_mechanics=args.v2)

        if args.concurrency <= 2:
            new_records = asyncio.run(
                run_plan(
                    remaining,
                    out_jsonl,
                    episode_runner=runner,
                    client_factory=factory,
                    concurrency=args.concurrency,
                    stop_fn=_step1_stop,
                )
            )
        else:
            async def _run_high_concurrency():
                sem = asyncio.Semaphore(args.concurrency)
                recs = []
                async def _one(row):
                    async with sem:
                        client = factory(row["model"])
                        try:
                            val = await runner(row["environment"], row["seed"], row["tier"], client)
                        except Exception as err:
                            val = {"reward": 0.0, "error": type(err).__name__, "harness": {"reason": "lifecycle_error", "turns": 0, "input_tokens": 0, "output_tokens": 0}}
                        events = client.redact(client.events)
                        rec = client.redact({**val, **row, "provider_events": events, "cost_usd": "0"})
                        with out_jsonl.open("a") as h:
                            h.write(json.dumps(rec, sort_keys=True, allow_nan=False) + "\n")
                        recs.append(rec)
                await asyncio.gather(*(_one(row) for row in remaining))
                return recs
            new_records = asyncio.run(_run_high_concurrency())
    wall_s = time.monotonic() - t0
    all_records = prior + new_records
    tool_stats = {"emitted": 0, "parsed_native": 0, "repaired": 0, "unrecoverable": 0}
    repairs = []
    for r in all_records:
        h = r.get("harness", {})
        ts = h.get("tool_stats") or {}
        for k in tool_stats:
            tool_stats[k] += ts.get(k, 0)
        for rep in h.get("repairs") or []:
            repairs.append({"environment": r["environment"], "tier": r["tier"], "seed": r["seed"], **rep})
    summary = {
        "model": args.model,
        "tag": args.tag,
        "smoke": args.smoke,
        "dev_manifest": args.dev_manifest,
        "env_meta": json.loads(args.env_meta),
        "total_planned": len(plan),
        "total_records": len(all_records),
        "stopped": any(_step1_stop(r) for r in new_records),
        "wall_seconds_run": round(wall_s, 3),
        "gpu_hours_run": round(wall_s / 3600.0, 4),
        "tool_stats": tool_stats,
        "repairs": repairs,
        "cells": _summarize(all_records),
        "records": all_records,
    }
    out_summary = Path("results") / f"step1_{args.tag}.json"
    out_summary.parent.mkdir(parents=True, exist_ok=True)
    out_summary.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(f"[{args.tag}] complete: records={len(all_records)}, wall={wall_s:.1f}s ({wall_s/3600:.4f} GPU-h), stopped={summary['stopped']}")
    for row in summary["cells"]:
        print(
            f"  {row['environment']} {row['tier']} n={row['n']} mean={row['mean_reward']:.4f} "
            f"dens={row['density']:.4f} mtt={row['max_total_tokens']} ref={row['refusals']} sf={row['solver_failures']}"
        )


if __name__ == "__main__":
    main()
