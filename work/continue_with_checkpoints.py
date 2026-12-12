"""Bounded offline continuation with durable checkpoints at every batch boundary."""
import sys,time,json,uuid,argparse,zipfile,hashlib
from pathlib import Path
from control_files import read_json,atomic_json,atomic_text
from process_health import process_alive
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser();p.add_argument('--target',type=int,required=True);p.add_argument('--chunks',type=int,default=64);a=p.parse_args()
 assert 1<=a.chunks<=128
 guard=read_json(ROOT/'outputs/verification/current-storage-guard.json');control=Path(guard['live_control_directory']);pid=guard['child_pid'];lock=control/'bounded-continuation.lock'
 import os
 if lock.exists():
  old=read_json(lock)
  if process_alive(old.get('pid')) is not False:raise RuntimeError('Another controller may be alive')
  lock.unlink()
 with lock.open('x') as f:json.dump(dict(pid=os.getpid(),worker_pid=pid),f)
 # Retain every checkpoint that predates this controller. Only superseded
 # pairs produced by this invocation are eligible for automatic cleanup.
 created_checkpoints=[];cleanup_log=[]
 def request(body):
  name=str(time.time_ns())+'-'+uuid.uuid4().hex[:8]+'.json';atomic_json(control/'inbox'/name,body);response=control/'responses'/name
  while not response.exists():
   if process_alive(pid) is not True:raise RuntimeError('Worker unavailable; no CPU restarted')
   time.sleep(.2)
  value=read_json(response)
  if not value.get('ok'):raise RuntimeError(json.dumps(value))
  return value['result']
 def checkpoint():
  saved=request(dict(operation='checkpoint'))
  with zipfile.ZipFile(saved['path']) as z:manifest=json.loads(z.read('manifest.json'))
  baseline=Path(saved['path']).with_suffix('.sources.zip');temporary=baseline.with_suffix('.partial')
  with zipfile.ZipFile(temporary,'w',compression=zipfile.ZIP_DEFLATED) as z:
   for name,digest in manifest['dependencies'].items():
    path=Path(name);data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:raise RuntimeError('Checkpoint source changed during archive')
    z.writestr(path.relative_to(ROOT).as_posix(),data)
   z.writestr('baseline-checkpoint.json',json.dumps(saved,indent=2))
  temporary.replace(baseline)
  created_checkpoints.append(Path(saved['path']).resolve())
  while len(created_checkpoints)>2:
   old=created_checkpoints.pop(0)
   for candidate in (old,old.with_suffix('.sources.zip')):
    if candidate.parent!=(ROOT/'outputs/checkpoints').resolve() or candidate==Path(saved['path']).resolve():raise RuntimeError('Invalid checkpoint cleanup path')
    if candidate.exists():
     cleanup_log.append(dict(path=str(candidate),bytes=candidate.stat().st_size,reason='Superseded checkpoint created by this controller'))
     candidate.unlink()
   atomic_json(control/'checkpoint-cleanup.json',dict(deleted=cleanup_log,retained=[str(v) for v in created_checkpoints]))
  print('DURABLE_CHECKPOINT '+json.dumps(saved),flush=True)
  return saved
 try:
  last_saved=None
  while True:
   if process_alive(pid) is not True:raise RuntimeError('Worker unavailable; no CPU restarted')
   state=read_json(control/'status.json')
   if state['state']=='host_error':raise RuntimeError(json.dumps(state))
   if state['state'] not in ['idle','paused']:time.sleep(.5);continue
   count=state['estimated_kernel_instructions'];reason=state['last_stop'];paused=(control/'pause.request').exists()
   if count!=last_saved:checkpoint();last_saved=count
   if paused or count>=a.target or reason!='Bounded kernel instruction probe completed':
    atomic_text(control/'pause.request','Checkpoint controller stopped at '+str(count))
    print('CONTROLLER_STOP '+json.dumps(read_json(control/'status.json')),flush=True);return
   report='efi-durable-continuation-'+str(time.time_ns())+'.json'
   print('BATCH_START '+json.dumps(dict(count=count,chunks=a.chunks,report=report)),flush=True)
   result=request(dict(operation='resume',chunks=a.chunks,report_name=report))
   print('BATCH_RESULT '+json.dumps(result),flush=True)
 except Exception:
  atomic_text(control/'pause.request','Controller error: retain CPU and checkpoint at next boundary')
  raise
 finally:
  if lock.exists() and read_json(lock).get('pid')==os.getpid():lock.unlink()
if __name__=='__main__':main()
