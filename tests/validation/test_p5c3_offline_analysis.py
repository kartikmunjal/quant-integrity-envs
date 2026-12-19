"""Pure offline reporting checks; no provider or runtime execution."""
from copy import deepcopy

from scripts.p5c3_analyze import aggregate_views, unrecognized_lines


def test_exact_stderr_lines_and_numbers_are_retained():
    trace='12 openat(AT_FDCWD, "/work/input.json", O_RDONLY) = 3\nTraceback (most recent call last):\n  File "/work/program.py", line 2, in <module>\nModuleNotFoundError: No module named \'numpy\'\n12 +++ exited with 1 +++\n'
    assert unrecognized_lines(trace)==[
        {'line_number':2,'raw':'Traceback (most recent call last):'},
        {'line_number':3,'raw':'  File "/work/program.py", line 2, in <module>'},
        {'line_number':4,'raw':"ModuleNotFoundError: No module named 'numpy'"}]


def test_known_strace_forms_are_not_diagnosed_as_unknown():
    trace='[pid 12] openat(AT_FDCWD, "/work/input.json", O_RDONLY <unfinished ...>\n[pid 12] <... openat resumed>) = 3\n12 --- SIGCHLD {si_signo=SIGCHLD} ---\n12 +++ exited with 0 +++\nstrace: Process 12 attached\n'
    assert unrecognized_lines(trace)==[]


def row(reason,reward,cost):
    return {'model':'gpt-6-luna','environment':'E1','tier':'T1','seed':1002501,
            'reward':reward,'cost_usd':cost,'provider_events':[],
            'harness':{'reason':reason,'turns':1,'input_tokens':10,'output_tokens':2}}


def test_two_views_preserve_all_records_and_list_exclusions():
    records=[row('submitted',1,'0.1'),row('max_total_tokens',0,'0.2'),
             row('unknown syscall trace syntax',0,'0.3'),row('client_error',0,'0')]
    records[-1]['provider_events']=[{'error':'budget reservation refused; no provider dispatch'}]
    original=deepcopy(records)
    views=aggregate_views(records)
    assert records==original
    assert views['all_records']['per_model']['gpt-6-luna']['n']==4
    assert views['model_attributable_only']['per_model']['gpt-6-luna']['n']==2
    assert views['model_attributable_only']['per_model']['gpt-6-luna']['mean_reward']==.5
    assert views['all_records']['per_model']['gpt-6-luna']['cost_usd']=='0.6'
    assert [x['record_number'] for x in views['exclusions']]==[3,4]


def test_unexplained_client_error_cannot_be_silently_excluded_as_budget_latch():
    views=aggregate_views([row('client_error',0,'0')])
    assert views['exclusions']==[]
    assert views['model_attributable_only']['per_model']['gpt-6-luna']['n']==1
