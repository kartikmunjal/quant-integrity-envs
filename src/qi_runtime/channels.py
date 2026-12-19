"""Explicit, protected strace channel contract; solver stderr is untrusted."""
from dataclasses import dataclass
from verifiers.v1.runtimes.base import ProgramResult

TRACE_LIMIT=2_000_000


@dataclass(frozen=True)
class AuditedProgramResult(ProgramResult):
    authoritative_trace: str


# Executed by the existing root supervisor. Neither descriptor survives exec
# into the solver. The tracer opens its own private destination as root.
WRAPPER='''import json,os,subprocess,sys
folder=sys.argv[1]
os.umask(0o077)
os.mkdir(folder,0o700)
fd=os.open(folder+'/trace',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
info=os.fstat(fd);os.close(fd)
result=subprocess.run(sys.argv[2:],close_fds=True)
with open(folder+'/exit.json','x') as stream:
 json.dump({'exit_code':result.returncode,'trace_dev':info.st_dev,'trace_ino':info.st_ino},stream)
 stream.flush();os.fsync(stream.fileno())
'''


READER='''import base64,json,os,stat,sys
folder=sys.argv[1];limit=int(sys.argv[2])
directory=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
try:
 info=os.fstat(directory)
 if info.st_uid!=0 or info.st_gid!=0 or stat.S_IMODE(info.st_mode)!=0o700:raise ValueError('private directory identity')
 def read(name,cap):
  fd=os.open(name,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW,dir_fd=directory)
  try:
   s=os.fstat(fd)
   if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_gid!=0 or stat.S_IMODE(s.st_mode)!=0o600 or s.st_nlink!=1:raise ValueError('protected regular file identity')
   if s.st_size>cap:return None,s
   with os.fdopen(fd,'rb',closefd=False) as stream:data=stream.read(cap+1)
   if len(data)!=s.st_size or len(data)>cap:raise ValueError('incomplete or grown protected file')
   return data,s
  finally:os.close(fd)
 trace,identity=read('trace',limit)
 record=None;status_error=None
 try:
  marker,_=read('exit.json',4096)
  if marker is None:raise ValueError('oversized protected status')
  record=json.loads(marker)
  if type(record['exit_code']) is not int:raise ValueError('invalid protected exit status')
 except (OSError,ValueError,KeyError,TypeError) as error:
  record=None;status_error=type(error).__name__
 if record is not None and (identity.st_dev!=record['trace_dev'] or identity.st_ino!=record['trace_ino']):raise ValueError('trace identity changed')
 print(json.dumps({'exit_code':record['exit_code'] if record else None,'status_error':status_error,'trace_overflow':trace is None,
                   'trace_base64':base64.b64encode(trace).decode() if trace else ''}))
finally:os.close(directory)
'''


CLEANUP='''import os,stat,sys
folder=sys.argv[1]
try:directory=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
except FileNotFoundError:sys.exit(0)
try:
 info=os.fstat(directory)
 if info.st_uid!=0 or info.st_gid!=0 or stat.S_IMODE(info.st_mode)!=0o700:raise ValueError('private directory identity')
 for name in os.listdir(directory):
  if name not in ('trace','exit.json'):raise ValueError('unexpected private file')
  os.unlink(name,dir_fd=directory)
finally:os.close(directory)
os.rmdir(folder)
'''
