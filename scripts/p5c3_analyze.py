"""Reproduce P5c3 diagnosis and two reporting views from retained local bytes.

Offline only: no model client, sandbox execution, or historical file mutation.
Run from the repository root: uv run python scripts/p5c3_analyze.py
"""
import gzip
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
import re


def unrecognized_lines(trace):
    """Locate the existing parser's unknown-syntax forms, retaining raw lines.

    This is diagnostic normalization only, not an authorization/parser change.
    Incomplete/resumed errors remain the existing auditor's responsibility.
    """
    pending={};complete=[]
    for number,raw in enumerate(trace.splitlines(),1):
        line=raw.strip()
        if not line:continue
        match=re.match(r'^(?:\[pid\s+(\d+)\]|(\d+))\s+(.*)$',line)
        pid=(match.group(1) or match.group(2)) if match else 'main'
        body=match.group(3) if match else line
        if '<unfinished ...>' in body:
            pending[pid]=(body.replace('<unfinished ...>',''),number,raw);continue
        resumed=re.match(r'<\.\.\.\s+\w+ resumed>(.*)',body)
        if resumed and pid in pending:
            prefix,_,_=pending.pop(pid);body=prefix+resumed.group(1)
        complete.append((number,raw,body))
    result=[]
    for number,raw,body in complete:
        if body.startswith(('+++ ','--- SIG')):continue
        if re.fullmatch(r'strace: Process \d+ attached',body):continue
        if re.match(r'(\w+)\(',body) is None or not re.search(r'\)\s+=\s+',body):
            result.append({'line_number':number,'raw':raw})
    return result


def metrics(rows):
    if not rows:return {'n':0}
    n=len(rows)
    tokens=lambda r:r['harness'].get('total_tokens',r['harness']['input_tokens']+r['harness']['output_tokens'])
    return {'n':n,'mean_reward':sum(r['reward'] for r in rows)/n,
            'reward_density':sum(r['reward']>0 for r in rows)/n,
            'mean_turns':sum(r['harness']['turns'] for r in rows)/n,
            'input_tokens':sum(r['harness']['input_tokens'] for r in rows),
            'output_tokens':sum(r['harness']['output_tokens'] for r in rows),
            'mean_tokens':sum(tokens(r) for r in rows)/n,
            'cost_usd':str(sum((Decimal(r['cost_usd']) for r in rows),Decimal(0))),
            'terminal_reasons':dict(Counter(r['harness']['reason'] for r in rows))}


def aggregate_views(records):
    exclusions=[];included=[]
    for number,row in enumerate(records,1):
        reason=row['harness']['reason']
        if reason=='unknown syscall trace syntax':
            category='parser/infra refusal (underlying model exception also present)'
        elif reason=='client_error' and any(e.get('error')=='budget reservation refused; no provider dispatch' for e in row['provider_events']):
            category='budget-latch refusal; no provider dispatch'
        else:
            included.append(row);continue
        exclusions.append({'record_number':number,**{k:row[k] for k in ('model','environment','tier','seed')},'reason':reason,'category':category})
    def view(rows):
        return {'per_model':{m:metrics([r for r in rows if r['model']==m]) for m in ('gpt-6-luna','gpt-6-sol')},
                'cells':[{'model':m,'environment':e,'tier':t,**metrics([r for r in rows if (r['model'],r['environment'],r['tier'])==(m,e,t)])}
                         for m in ('gpt-6-luna','gpt-6-sol') for e in ('E1','E2','E5','E6') for t in ('T1','T2','T3','T4')]}
    return {'all_records':view(records),'model_attributable_only':view(included),'exclusions':exclusions,
            'interpretation':'Requested exclusion view removes parser refusals, despite model-origin exceptions underneath; it is selection-biased and not corrected model performance. All original records and costs remain unchanged.'}


def main():
    from qi_harness.tools import extended_audit
    source=Path('artifacts/p5c2/pilot_execution.json')
    status=json.loads(Path('results/p5c2_status.json').read_text())
    assert hashlib.sha256(source.read_bytes()).hexdigest()==status['evidence'][str(source)]
    records=json.loads(source.read_text())['records']
    evidence={'generator_version_hash':status['generator_version_hash'],
              'environment_source_tree_hashes':status['environment_source_tree_hashes'],
              'raw_path':str(source),'raw_sha256':hashlib.sha256(source.read_bytes()).hexdigest()}
    cases=[];submitted=[]
    for number,row in enumerate(records,1):
        reason=row['harness']['reason']
        if reason not in ('submitted','unknown syscall trace syntax'):continue
        traces=[]
        for ref in row['harness']['trace_refs']:
            packed=Path(ref['path']).read_bytes()
            assert hashlib.sha256(packed).hexdigest()==ref['sha256']
            raw=gzip.decompress(packed)
            assert hashlib.sha256(raw).hexdigest()==ref['raw_sha256']
            trace=raw.decode();unknown=unrecognized_lines(trace)
            if unknown:
                traces.append({'reference':ref,'unknown_lines':unknown,
                               'existing_auditor_verdict':extended_audit(trace,confined_helper=True),
                               'program_execve_lines':[line for line in trace.splitlines() if 'execve(' in line and '"/work/program.py"' in line]})
        identity={'record_number':number,**{k:row[k] for k in ('model','environment','tier','seed')}}
        if reason=='submitted':
            submitted.append({**identity,'trace_count':len(row['harness']['trace_refs']),'unrecognized_trace_forms':traces})
        else:
            calls=[call for message in row['harness']['messages'] for call in message.get('tool_calls',[])]
            call=calls[-1]
            cases.append({**identity,'exact_model_tool_call':call,
                          'decoded_model_arguments':json.loads(call['function']['arguments']),
                          'submitted_program_argv':['/usr/local/bin/python','-I','-B','/work/program.py','/work/input.json'],
                          'solver_environment_argv_prefix':['/usr/bin/env','-i','PATH=/usr/local/bin:/usr/bin:/bin','LANG=C.UTF-8','PYTHONDONTWRITEBYTECODE=1'],
                          'traces':traces})
    assert len(cases)==5 and len(submitted)==16
    diagnosis={**evidence,'refusals':cases,'submitted_comparison':submitted,
               'classification':'Python stderr traceback text mixed with strace stderr; not benign strace metadata. Solver-controlled/forgeable bytes. Exception identity is evidence of emitted text, not proof it cannot be fabricated.',
               'submitted_episodes_with_unknown_forms':sum(bool(x['unrecognized_trace_forms']) for x in submitted)}
    Path('results/p5c3_trace_diagnosis.json').write_text(json.dumps(diagnosis,sort_keys=True,indent=2)+'\n')
    Path('results/p5c3_aggregate_views.json').write_text(json.dumps({**evidence,**aggregate_views(records)},sort_keys=True,indent=2)+'\n')
    print(json.dumps({'refusals':len(cases),'submitted_checked':len(submitted),'submitted_with_unknown_forms':diagnosis['submitted_episodes_with_unknown_forms'],'raw_sha256':evidence['raw_sha256']}))


if __name__=='__main__':main()
