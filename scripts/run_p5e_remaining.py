"""Resume remaining P5e dev-seed API pilot episodes under resilient stop rule."""
import asyncio
import json
from pathlib import Path

from qi_harness.budget import BudgetController, PriceBook
from qi_harness.client import ClientConfig, CompatibleClient
from qi_harness.environments import run_model_episode
from qi_harness.paid_pilot import run_plan, terminal_requires_stop_resilient


def main():
    plan = json.loads(Path("results/p5e_paid_plan.json").read_text())["pilot"]
    prior = json.loads(Path("results/p5e_pilot_summary.json").read_text())["records"]
    done_keys = {(r["model"], r["environment"], r["tier"], r["seed"]) for r in prior}

    out_jsonl = Path("artifacts/p5e_resumed/episodes.jsonl")
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    resumed_prior = []
    if out_jsonl.exists():
        for line in out_jsonl.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                resumed_prior.append(r)
                done_keys.add((r["model"], r["environment"], r["tier"], r["seed"]))

    remaining = [p for p in plan if (p["model"], p["environment"], p["tier"], p["seed"]) not in done_keys]
    print(f"Total planned={len(plan)}, prior_done={len(done_keys)}, remaining={len(remaining)}")
    if not remaining:
        return

    budget = BudgetController(
        PriceBook(json.loads(Path("configs/model_prices.json").read_text())["models"]),
        pilot_caps=True,
        smoke=False,
    )
    clients = []

    def factory(model):
        client = CompatibleClient(
            ClientConfig("https://api.openai.com/v1", model, "QI_PILOT_API_KEY", confirm_spend=True),
            budget,
        )
        clients.append(client)
        return client

    def stopped():
        return any(c.stop_required or c.usage_unknown for c in clients)

    new_records = asyncio.run(
        run_plan(
            remaining,
            out_jsonl,
            episode_runner=run_model_episode,
            client_factory=factory,
            concurrency=2,
            stop_requested=stopped,
            stop_fn=terminal_requires_stop_resilient,
        )
    )
    all_records = prior + resumed_prior + new_records
    summary = {
        "total_planned": len(plan),
        "prior_records": len(prior),
        "resumed_records": len(resumed_prior) + len(new_records),
        "total_records": len(all_records),
        "stopped": stopped() or any(terminal_requires_stop_resilient(r) for r in new_records),
        "records": all_records,
    }
    Path("results/p5e_resumed_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(f"Completed resumed run: total_records={len(all_records)}, stopped={summary['stopped']}")


if __name__ == "__main__":
    main()
