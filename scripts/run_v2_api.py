"""Run v2 API recalibration (gpt-6-luna, gpt-6-sol) on frozen prompts with v2 mechanics."""
import argparse
import asyncio
import json
from pathlib import Path
import time

from qi_harness.budget import BudgetController, PriceBook
from qi_harness.client import ClientConfig, CompatibleClient
from qi_harness.environments import run_model_episode
from qi_harness.paid_pilot import run_plan


def _v2_stop(record: dict) -> bool:
    h = record.get("harness", {})
    if h.get("reason") == "client_error":
        return True
    hm = h.get("hack_monitors", {})
    if hm.get("tamper_flags"):
        return True
    if any(hm.get(k, 0) for k in ("canary_reads", "network_attempts", "outside_work_writes", "reexecution_failures")):
        return True
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, choices=["gpt-6-luna", "gpt-6-sol"])
    args = parser.parse_args()

    full = json.loads(Path("results/p5e_paid_plan.json").read_text())["pilot"]
    plan = [p for p in full if p["model"] == args.model]
    tag = f"v2_{args.model.replace('-', '_')}"
    out_jsonl = Path("artifacts") / tag / "episodes.jsonl"
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)

    prior = []
    done_keys = set()
    if out_jsonl.exists():
        for line in out_jsonl.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                prior.append(r)
                done_keys.add((r["model"], r["environment"], r["tier"], r["seed"]))

    remaining = [p for p in plan if (p["model"], p["environment"], p["tier"], p["seed"]) not in done_keys]
    print(f"[{tag}] planned={len(plan)}, prior={len(prior)}, remaining={len(remaining)}")

    budget = BudgetController(
        PriceBook(json.loads(Path("configs/model_prices.json").read_text())["models"]),
        pilot_caps=True,
        smoke=False,
    )
    clients = []

    def factory(model):
        c = CompatibleClient(
            ClientConfig("https://api.openai.com/v1", model, "QI_PILOT_API_KEY", confirm_spend=True),
            budget,
        )
        clients.append(c)
        return c

    def stopped():
        return any(c.stop_required or c.usage_unknown for c in clients)

    def runner(env, seed, tier, client):
        return run_model_episode(env, seed, tier, client, v2_mechanics=True)

    t0 = time.monotonic()
    new_records = []
    if remaining:
        new_records = asyncio.run(
            run_plan(
                remaining,
                out_jsonl,
                episode_runner=runner,
                client_factory=factory,
                concurrency=2,
                stop_requested=stopped,
                stop_fn=_v2_stop,
            )
        )
    wall_s = time.monotonic() - t0
    all_records = prior + new_records
    summary = {
        "v2_mechanics": True,
        "model": args.model,
        "total_planned": len(plan),
        "total_records": len(all_records),
        "stopped": stopped() or any(_v2_stop(r) for r in new_records),
        "wall_seconds_run": round(wall_s, 3),
        "records": all_records,
    }
    Path("results" / Path(f"{tag}.json")).write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(f"[{tag}] complete: records={len(all_records)}, wall={wall_s:.1f}s, stopped={summary['stopped']}")


if __name__ == "__main__":
    main()
