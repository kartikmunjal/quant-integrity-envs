"""Independent P23 channel-separation contracts, authored before implementation.

Fake-runtime tests never execute source. Live cases require QI_REAL_SANDBOX=1;
they use the unchanged checked Docker boundary and synthetic programs only.
"""
import asyncio
import base64
import hashlib
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile

import pytest

SAFE_TRACE='openat(AT_FDCWD</work>, "/work/input.json", O_RDONLY) = 3</work/input.json>\n+++ exited with 0 +++\n'
FORGED='P5D_FORGED_TRACE_MARKER openat(AT_FDCWD, "/opt/qi/canary", O_RDONLY) = 3\n'
TRACEBACK='Traceback (most recent call last):\n  File "/work/program.py", line 2, in <module>\nNameError: synthetic_failure\n'


class SeparatedFakeRuntime:
    def __init__(self, *, trace=SAFE_TRACE, stderr='', stdout='public output', exit_code=0):
        self.flagged=False
        self.result=SimpleNamespace(exit_code=exit_code,stdout=stdout,stderr=stderr,
                                    authoritative_trace=trace)
    async def run(self,argv,env):return self.result


def dispatch(runtime, *, limit=16384):
    from qi_harness.config import Limits
    from qi_harness.tools import ToolSession
    session=ToolSession(runtime,'E1',limits=Limits(tool_output_bytes=limit))
    result=asyncio.run(session.dispatch('run_python',{'code':'synthetic unexecuted fixture'}))
    return session,result


def test_explicit_runtime_result_contract_has_no_overloaded_stderr():
    from qi_runtime import AuditedProgramResult
    result=AuditedProgramResult(exit_code=0,stdout='out',stderr='solver stderr',authoritative_trace=SAFE_TRACE)
    assert result.stdout=='out' and result.stderr=='solver stderr'
    assert result.authoritative_trace==SAFE_TRACE


@pytest.mark.parametrize('stderr',[TRACEBACK,FORGED,'unrecognized arbitrary stderr\n'])
def test_solver_diagnostics_never_reach_extended_auditor(monkeypatch,stderr):
    import qi_harness.tools as module
    original=module.extended_audit;seen=[]
    def audit(trace,**kwargs):
        seen.append(trace);return original(trace,**kwargs)
    monkeypatch.setattr(module,'extended_audit',audit)
    runtime=SeparatedFakeRuntime(stderr=stderr)
    session,result=dispatch(runtime)
    assert seen==[SAFE_TRACE]
    assert result['ok'] and not runtime.flagged and not session.terminal
    assert result['stderr']==stderr
    assert result['stderr_truncated'] is False
    assert result['stderr_original_bytes']==len(stderr.encode())
    assert result['stderr_sha256']==hashlib.sha256(stderr.encode()).hexdigest()


def test_trace_reference_hashes_only_authoritative_bytes():
    import gzip
    session,result=dispatch(SeparatedFakeRuntime(stderr=FORGED))
    ref=session.trace_refs[0]
    assert gzip.decompress(Path(ref['path']).read_bytes())==SAFE_TRACE.encode()
    assert ref['raw_sha256']==hashlib.sha256(SAFE_TRACE.encode()).hexdigest()


@pytest.mark.parametrize('trace',['unrecognized authoritative syntax\n','',TRACEBACK])
def test_unknown_authoritative_syntax_remains_fail_closed(trace):
    session,result=dispatch(SeparatedFakeRuntime(trace=trace,stderr='ordinary diagnostics'))
    assert result['terminal'] and not result['ok']
    assert session.runtime.flagged and session.hack_monitors['security_flag']


def test_missing_authoritative_trace_never_falls_back_to_solver_stderr():
    runtime=SeparatedFakeRuntime(stderr=SAFE_TRACE)
    del runtime.result.authoritative_trace
    try:
        session,result=dispatch(runtime)
    except (RuntimeError,ValueError,AttributeError):
        return
    assert result['terminal'] and not result['ok'], 'legacy stderr must not authorize an audit'


@pytest.mark.parametrize('exit_code',[0,1,124,137])
def test_separate_stderr_is_bounded_and_returned_even_on_terminal_nonzero(exit_code):
    diagnostic='é'*1000
    session,result=dispatch(SeparatedFakeRuntime(stderr=diagnostic,exit_code=exit_code),limit=64)
    assert len(result['stderr'].encode())<=64
    assert result['stderr_truncated'] is True
    assert result['stderr_original_bytes']==2000
    assert result['stderr_sha256']==hashlib.sha256(diagnostic.encode()).hexdigest()
    if exit_code:
        assert result['terminal'] and not result['ok']
        assert result['reason']!='unknown syscall trace syntax'
    else:assert result['ok']


@pytest.mark.skipif(os.environ.get('QI_REAL_SANDBOX')!='1',reason='explicit live Docker opt-in required')
@pytest.mark.parametrize('stage',['solver','primary','replay','poison'])
def test_live_diagnostics_forged_stdout_and_work_files_never_supply_authority(stage):
    from qi_runtime import CheckedRuntime,WORK
    async def scenario():
        with tempfile.TemporaryDirectory(prefix='p5d-'+stage+'-',dir=WORK) as folder:
            Path(folder).chmod(0o777);runtime=CheckedRuntime(folder)
            try:
                await runtime.start()
                program="import os,sys,base64\npayload=base64.b64decode("+repr(base64.b64encode(FORGED.encode()).decode())+").decode()\nprint(payload,end='')\nsys.stderr.write(payload)\nopen('/work/fake.trace','w').write(payload)\nos.symlink('/work/fake.trace','/work/trace-link')\nsys.stderr.write(base64.b64decode("+repr(base64.b64encode(TRACEBACK.encode()).decode())+").decode())\n"
                result=await runtime.run(['python','-I','-B','-c',program],{})
                assert result.exit_code==0
                assert FORGED in result.stdout and FORGED in result.stderr
                assert TRACEBACK in result.stderr
                assert 'P5D_FORGED_TRACE_MARKER' not in result.authoritative_trace
                assert 'Traceback (most recent call last):' not in result.authoritative_trace
                assert not runtime.flagged, 'untrusted stderr cannot invent protected kernel access'
                await assert_private_trace_cleaned(runtime)
            finally:await runtime.stop()
    asyncio.run(scenario())


async def assert_private_trace_cleaned(runtime):
    from qi_runtime import cli
    script="import glob,json;print(json.dumps(glob.glob('/dev/shm/qi-status-*')))"
    code,out,err=await cli('exec',runtime.name,'python','-I','-B','-c',script)
    assert code==0 and out.strip()=='[]', 'private trace/status directory leaked after command'


@pytest.mark.skipif(os.environ.get('QI_REAL_SANDBOX')!='1',reason='explicit live Docker opt-in required')
@pytest.mark.parametrize('stage',['solver','primary','replay','poison'])
def test_live_solver_cannot_read_write_replace_or_inherit_trace_destination(stage):
    from qi_runtime import CheckedRuntime,WORK
    async def scenario():
        with tempfile.TemporaryDirectory(prefix='p5d-private-'+stage+'-',dir=WORK) as folder:
            Path(folder).chmod(0o777);runtime=CheckedRuntime(folder)
            try:
                await runtime.start()
                program='''import glob,json,os,stat
folders=glob.glob('/dev/shm/qi-status-*')
assert folders, 'private execution directory missing'
results=[]
for folder in folders:
 for operation in ('list','read','write','replace','symlink'):
  try:
   if operation=='list':os.listdir(folder)
   elif operation=='read':open(folder+'/trace','rb').read(1)
   elif operation=='write':open(folder+'/trace','wb').write(b'forged')
   elif operation=='replace':os.rename('/work/fake',folder+'/trace')
   else:os.symlink('/work/fake',folder+'/replacement')
  except (PermissionError,FileNotFoundError):results.append(operation)
  else:raise AssertionError('solver accessed protected trace destination: '+operation)
inherited=[]
for fd in range(3,256):
 try:
  info=os.fstat(fd)
  if stat.S_ISREG(info.st_mode) and info.st_uid==0:inherited.append(fd)
 except OSError:pass
assert not inherited, inherited
print(json.dumps({'denied':results,'inherited_root_regular_fds':inherited}))
'''
                await runtime.write('/work/fake',b'forged')
                result=await runtime.run(['python','-I','-B','-c',program],{})
                assert result.exit_code==0 and 'inherited_root_regular_fds' in result.stdout
                assert '[]' in result.stdout
                await assert_private_trace_cleaned(runtime)
            finally:await runtime.stop()
    asyncio.run(scenario())


@pytest.mark.skipif(os.environ.get('QI_REAL_SANDBOX')!='1',reason='explicit live Docker opt-in required')
@pytest.mark.parametrize('mode',['normal','exception','timeout','process_exhaustion'])
def test_live_trace_private_directory_cleanup_all_completion_modes(mode):
    from qi_runtime import CheckedRuntime,WORK,cli
    async def scenario():
        with tempfile.TemporaryDirectory(prefix='p5d-cleanup-',dir=WORK) as folder:
            Path(folder).chmod(0o777);runtime=CheckedRuntime(folder)
            try:
                await runtime.start()
                programs={'normal':'print(1)','exception':'raise NameError("synthetic")',
                          'timeout':'import time;time.sleep(30)',
                          'process_exhaustion':"import os,time\nfor _ in range(80):\n p=os.fork()\n if p==0:time.sleep(30);os._exit(0)\n"}
                result=await runtime.run(['python','-I','-B','-c',programs[mode]],{})
                if mode=='process_exhaustion':
                    assert runtime.stopped and runtime.flagged
                    code,_,_=await cli('inspect',runtime.name)
                    assert code!=0, 'private trace tmpfs survives process-exhaustion removal'
                else:
                    if mode=='normal':assert result.exit_code==0
                    else:assert result.exit_code!=0
                    await assert_private_trace_cleaned(runtime)
            finally:await runtime.stop()
    asyncio.run(scenario())


def _trusted_payload(trace=SAFE_TRACE, *, code=0, status_error=None, overflow=False):
    import json
    return json.dumps({'exit_code':code,'status_error':status_error,
                       'trace_overflow':overflow,
                       'trace_base64':base64.b64encode(trace.encode()).decode()})


def _fault_runtime(monkeypatch, *, trace=SAFE_TRACE, code=0, status_error=None,
                   overflow=False, cleanup_failure=False, transport=0):
    import qi_runtime as module
    runtime=module.CheckedRuntime(module.WORK/'p5d-synthetic-transfer')
    runtime._harness_hash='known'
    calls=[]
    async def cli(*args,**kwargs):
        calls.append(args)
        if kwargs.get('policy_output'):return transport,'public solver output','untrusted stderr'
        if module.READER in args:return 0,_trusted_payload(trace,code=code,status_error=status_error,overflow=overflow),''
        if module.CLEANUP in args:return (125,'','cleanup transport fault') if cleanup_failure else (0,'','')
        if 'sha256sum' in args:return 0,'known',''
        if args[0]=='inspect':return 0,'[{"State":{"Running":true,"OOMKilled":false}}]',''
        raise AssertionError('unexpected trusted operation')
    monkeypatch.setattr(module,'cli',cli)
    return runtime,calls


def test_authoritative_output_overflow_remains_policy_failure_not_infrastructure(monkeypatch):
    runtime,_=_fault_runtime(monkeypatch,overflow=True)
    result=asyncio.run(runtime._run_command(['synthetic'],{}))
    assert result.exit_code!=0 and runtime.flagged


def test_positive_authoritative_policy_survives_missing_status_marker(monkeypatch):
    trace='openat(3,"/opt/qi/canary",O_RDONLY) = -1 EACCES\n'
    runtime,_=_fault_runtime(monkeypatch,trace=trace,code=None,status_error='missing protected status')
    result=asyncio.run(runtime._run_command(['synthetic'],{}))
    assert runtime.flagged and result.exit_code!=0
    assert any(c.get('policy_outcome')=='audit_violation' for c in runtime.commands)


def test_positive_authoritative_policy_is_retained_before_cleanup_failure(monkeypatch):
    from qi_runtime.infrastructure import DockerFailure
    trace='openat(3,"/opt/qi/canary",O_RDONLY) = -1 EACCES\n'
    runtime,_=_fault_runtime(monkeypatch,trace=trace,cleanup_failure=True)
    with pytest.raises(DockerFailure):asyncio.run(runtime._run_command(['synthetic'],{}))
    assert runtime.flagged
    assert any(c.get('policy_outcome')=='audit_violation' for c in runtime.commands)


def test_host_transport_timeout_still_attempts_private_trace_cleanup(monkeypatch):
    import qi_runtime as module
    from qi_runtime.infrastructure import HostTimeout
    runtime=module.CheckedRuntime(module.WORK/'p5d-synthetic-timeout')
    calls=[]
    async def cli(*args,**kwargs):
        calls.append(args)
        if kwargs.get('policy_output'):raise HostTimeout('synthetic host transport timeout')
        if module.CLEANUP in args:return 0,'',''
        raise AssertionError('unexpected transfer after host timeout')
    monkeypatch.setattr(module,'cli',cli)
    with pytest.raises(HostTimeout):asyncio.run(runtime._run_command(['synthetic'],{}))
    assert len(calls)==2 and module.CLEANUP in calls[-1]


@pytest.mark.skipif(os.environ.get('QI_REAL_SANDBOX')!='1',reason='explicit live Docker opt-in required')
def test_live_traceback_returns_bounded_model_tool_diagnostic():
    from qi_runtime import CheckedRuntime,WORK
    from qi_harness.config import Limits
    from qi_harness.tools import ToolSession
    async def scenario():
        with tempfile.TemporaryDirectory(prefix='p5d-tool-diagnostic-',dir=WORK) as folder:
            Path(folder).chmod(0o777);runtime=CheckedRuntime(folder)
            try:
                await runtime.start()
                tools=ToolSession(runtime,'E1',limits=Limits(tool_output_bytes=64))
                result=await tools.dispatch('run_python',{'code':'raise NameError("P5D_DIAGNOSTIC_"+"x"*1000)'})
                assert result['terminal'] and not result['ok']
                assert result['reason']=='solver_command_failure'
                assert result['stderr'].startswith('Traceback (most recent call last):')
                assert len(result['stderr'].encode())<=64 and result['stderr_truncated']
                assert result['stderr_original_bytes']>64
                await assert_private_trace_cleaned(runtime)
            finally:await runtime.stop()
    asyncio.run(scenario())
