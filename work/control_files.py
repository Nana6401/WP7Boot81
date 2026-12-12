"""Same-directory atomic text publication with bounded Windows sharing retries."""
import os,time,uuid,json
from pathlib import Path
def replace_with_retry(source,target,timeout=3):
 deadline=time.monotonic()+timeout;attempts=0
 while True:
  try:os.replace(source,target);return attempts
  except OSError as e:
   sharing=isinstance(e,PermissionError) or getattr(e,'winerror',None) in (5,32,33)
   if not sharing or time.monotonic()>=deadline:raise
   attempts+=1;time.sleep(min(.005+attempts*.003,.05))
def atomic_text(target,text):
 target=Path(target);temporary=target.with_name(target.name+'.'+uuid.uuid4().hex+'.tmp')
 try:
  with temporary.open('x',encoding='utf-8',newline='\n') as stream:stream.write(text)
  return replace_with_retry(temporary,target)
 finally:
  if temporary.exists():
   try:temporary.unlink()
   except OSError:pass
def atomic_json(target,value):return atomic_text(target,json.dumps(value,indent=2))
def read_json(target,timeout=3):
 deadline=time.monotonic()+timeout
 while True:
  try:return json.loads(Path(target).read_text(encoding='utf-8'))
  except (PermissionError,FileNotFoundError,json.JSONDecodeError):
   if time.monotonic()>=deadline:raise
   time.sleep(.01)
def remove_with_retry(path,timeout=3):
 deadline=time.monotonic()+timeout
 while True:
  try:Path(path).unlink();return
  except FileNotFoundError:return
  except PermissionError:
   if time.monotonic()>=deadline:raise
   time.sleep(.02)
