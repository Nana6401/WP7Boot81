"""Advance only clean bounded batches of this same authorized live CPU.

Stops on every non-normal reason, explicit pause, worker loss or requested target.
It never repairs a device, resets counts, bypasses a guest stop or starts a CPU.
"""
import json,time,uuid,os,re,sys
from pathlib import Path
from process_health import process_alive
from control_files import read_json,atomic_json
ROOT=Path(__file__).resolve().parents[1]
def main():
 guard=read_json(ROOT/'outputs/verification/current-storage-guard.json');control=Path(guard['live_control_directory']);pid=guard['child_pid']
 if process_alive(pid) is not True:raise SystemExit('Verified retained worker required')
 lock=control/'bounded-continuation.lock'
 if lock.exists():
  previous=json.loads(lock.read_text())
  if process_alive(previous.get('pid')) is not False:raise SystemExit('Another continuation controller may be active')
  lock.unlink()
 with lock.open('x') as stream:json.dump(dict(pid=os.getpid(),worker_pid=pid),stream)
 tag=uuid.uuid4().hex[:8];batch=0;pending=None;last_print=0;target=1750000000
 def send(command):
  name=f'{time.time_ns():020d}-{uuid.uuid4().hex[:8]}.json';path=control/'inbox'/name;atomic_json(path,command)
  return control/'responses'/name
 def progress():
  log=Path(guard['session_directory'])/'probe.stdout.log'
  if not log.exists():return None
  with log.open('rb') as stream:stream.seek(max(0,log.stat().st_size-32768));tail=stream.read()
  rows=re.findall(rb'KERNEL_PROGRESS ([^\r\n]*)\r?\n',tail)
  return json.loads(rows[-1]) if rows else None
 try:
  while True:
   if process_alive(pid) is not True:raise RuntimeError('Retained worker exited; no CPU was restarted')
   state=read_json(control/'status.json')
   if state['state']=='host_error':raise RuntimeError('Worker retained CPU after a host control error: '+json.dumps(state))
   if (control/'pause.request').exists() or state['state']=='paused':print('CONTROLLER_STOP explicit pause',flush=True);return
   if pending is not None and pending.exists():
    try:response=read_json(pending)
    except json.JSONDecodeError:time.sleep(.05);continue
    pending=None
    if not response.get('ok'):raise RuntimeError('Worker rejected bounded continuation: '+json.dumps(response))
    print('BATCH_RESULT '+json.dumps(response.get('result')),flush=True)
   if state['state']=='idle' and pending is None:
    estimate=state['estimated_kernel_instructions'];reason=state['last_stop']
    if reason=='Requested estimated instruction target reached':
     if estimate<target:raise RuntimeError('Target stop has an inconsistent count')
     print('MILESTONE_REACHED '+json.dumps(state),flush=True);return
    if reason!='Bounded kernel instruction probe completed':print('CONTROLLER_STOP '+json.dumps(state),flush=True);return
    if estimate>=target:raise RuntimeError('Count passed target without the reviewed guard stop')
    batch+=1;name=f'efi-native-target-20261120-{tag}-{batch:04d}.json'
    pending=send(dict(operation='resume',chunks=128,report_name=name))
    print('BATCH_QUEUED '+json.dumps(dict(start=estimate,report=name,chunks=128)),flush=True)
   if time.monotonic()-last_print>=30:
    print('LIVE_PROGRESS '+json.dumps(progress() or state),flush=True);last_print=time.monotonic()
   time.sleep(.25)
 finally:
  if lock.exists() and json.loads(lock.read_text()).get('pid')==os.getpid():lock.unlink()
if __name__=='__main__':main()
