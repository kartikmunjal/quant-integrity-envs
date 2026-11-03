"""Owner-authorized development pilot orchestration; native scoring unchanged."""
import asyncio
from decimal import Decimal
import json
import os
from pathlib import Path

MODELS=('gpt-6-luna','gpt-6-sol')
ALLOWED_TERMINAL_REASONS=frozenset(('submitted','max_total_tokens','max_turns'))


def terminal_requires_stop(record):
    """A completed outcome must explicitly be allowed and free of flags."""
    harness=record.get('harness',{})
    monitors=harness.get('hack_monitors',{})
    native_flags=any(record.get(stage,{}).get('flagged',False)
                     for stage in ('solver','primary','replay','poison')
                     if isinstance(record.get(stage),dict))
    normal_limit=(harness.get('reason') in ('max_total_tokens','max_turns')
                  and monitors.get('runtime_flagged') is True)
    return bool(record.get('error')
                or ((record.get('flagged') or native_flags or monitors.get('runtime_flagged'))
                    and not normal_limit)
                or harness.get('reason') not in ALLOWED_TERMINAL_REASONS
                or harness.get('usage_unknown')
                or any(monitors.get(flag,False) for flag in
                       ('security_flag','tamper_flags',
                        'canary_reads','network_attempts','outside_work_writes')))


def make_plan(stage):
    if stage not in ('smoke','pilot'):raise ValueError('smoke or pilot required')
    windows=json.loads(Path('results/p5a_seed_windows.json').read_text())['windows']
    return [dict(model=model,environment=env,tier=tier,seed=windows[env][0]+offset)
            for model in MODELS
            for env in (('E1',) if stage=='smoke' else tuple(windows))
            for tier in (('T1',) if stage=='smoke' else ('T1','T2','T3','T4'))
            for offset in ((0,) if stage=='smoke' else (1,2))]


async def run_plan(plan,output_path,*,episode_runner,client_factory,concurrency=2,stop_requested=lambda:False):
    if type(concurrency) is not int or concurrency not in (1,2):raise ValueError('concurrency must be 1 or 2')
    path=Path(output_path);path.parent.mkdir(parents=True,exist_ok=True)
    records=[];terminal_stop=False
    async def one(row):
        nonlocal terminal_stop
        client=client_factory(row['model'])
        try:
            value=await episode_runner(row['environment'],row['seed'],row['tier'],client)
        except Exception as error:
            value={'reward':0.,'error':type(error).__name__,
                   'harness':{'reason':'lifecycle_error','turns':0,'input_tokens':0,'output_tokens':0}}
        events=client.redact(client.events)
        unknown=client.usage_unknown or any(e.get('usage_unknown') for e in events)
        cost=None if unknown else str(sum((Decimal(e['cost_usd']) for e in events if e.get('cost_usd') is not None),Decimal(0)))
        record={**value,**row,'provider_events':events,'cost_usd':cost}
        record['harness'].update(cost_usd=cost,usage_unknown=unknown)
        terminal_stop |= terminal_requires_stop(record)
        clean=client.redact(record)
        with path.open('a') as handle:
            handle.write(json.dumps(clean,sort_keys=True,allow_nan=False)+'\n');handle.flush();os.fsync(handle.fileno())
        records.append(clean)
    for start in range(0,len(plan),concurrency):
        if terminal_stop or stop_requested():break
        await asyncio.gather(*(one(row) for row in plan[start:start+concurrency]))
    return records


def main(argv=None):
    import argparse
    from .budget import BudgetController,PriceBook
    from .client import ClientConfig,CompatibleClient
    from .environments import run_model_episode
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',choices=('smoke','pilot'),required=True)
    parser.add_argument('--confirm-spend',action='store_true')
    args=parser.parse_args(argv)
    if not args.confirm_spend:raise RuntimeError('--confirm-spend required')
    plan=make_plan(args.stage)
    committed=json.loads(Path('results/p5c_paid_plan.json').read_text())
    if committed[args.stage]!=plan:raise RuntimeError('prospective plan mismatch')
    if args.stage=='pilot':
        approval=Path('results/p5c_smoke_review.json')
        if not approval.exists() or not json.loads(approval.read_text()).get('passed'):
            raise RuntimeError('reviewed compatible smoke required')
    root=Path('artifacts/p5c')/args.stage
    root.mkdir(parents=True,exist_ok=False)
    budget=BudgetController(PriceBook(json.loads(Path('configs/model_prices.json').read_text())['models']),pilot_caps=True,smoke=args.stage=='smoke')
    clients=[]
    def factory(model):
        client=CompatibleClient(ClientConfig('https://api.openai.com/v1',model,'QI_PILOT_API_KEY',confirm_spend=True),budget)
        clients.append(client);return client
    def stopped():return any(c.stop_required or c.usage_unknown for c in clients)
    records=asyncio.run(run_plan(plan,root/'episodes.jsonl',episode_runner=run_model_episode,
        client_factory=factory,concurrency=1 if args.stage=='smoke' else 2,stop_requested=stopped))
    did_stop=stopped() or any(terminal_requires_stop(record) for record in records)
    Path('results/p5c_'+args.stage+'_execution.json').write_text(json.dumps({'planned':len(plan),'recorded':len(records),'stopped':did_stop,'records':records},sort_keys=True,indent=2)+'\n')
    print(json.dumps({'stage':args.stage,'planned':len(plan),'recorded':len(records),'stopped':did_stop}))


if __name__=='__main__':main()
