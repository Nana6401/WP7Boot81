"""Send a bounded local command to the currently monitored live offline probe."""
import argparse,json,time,uuid
from pathlib import Path
from control_files import read_json,atomic_json,atomic_text
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('operation',choices=['status','inspect','reload_adapters','resume','snapshot','pause','checkpoint','close'])
 p.add_argument('--chunks',type=int);p.add_argument('--report-name');p.add_argument('--address');p.add_argument('--size',type=int,choices=[1,2,4,8]);p.add_argument('--write',action='store_true');p.add_argument('--wait',type=float,default=0)
 a=p.parse_args()
 if not 0<=a.wait<=30:p.error('Wait must be 0..30 seconds')
 state=read_json(ROOT/'outputs/verification/current-storage-guard.json')
 if state.get('stop_reason') and a.operation!='status':raise SystemExit('The monitored probe is no longer running')
 if not state.get('live_control_directory'):raise SystemExit('The monitored probe is not in live mode')
 control=Path(state['live_control_directory']).resolve()
 if (ROOT/'work').resolve() not in control.parents:raise SystemExit('Invalid live control directory')
 status=read_json(control/'status.json')
 from process_health import process_alive
 alive=process_alive(state.get('child_pid'))
 if alive is False:
  checkpoint=dict(status);status.update(state='worker_unavailable',last_checkpoint_state=checkpoint['state'],cpu_state_retained=False,explanation='Saved status is historical; worker process has exited. JSON reports do not restore RAM.')
 if a.operation=='status':print(json.dumps(status,indent=2));return
 if alive is not True:raise SystemExit('Cannot contact a verified running worker; no command queued')
 if a.operation=='pause':
  atomic_text(control/'pause.request','Explicit pause request '+str(time.time_ns()))
  a.operation='checkpoint'
  if not a.wait:a.wait=30
 if status['state']=='booting':raise SystemExit('Initial probe is still booting; pause flag saved, commands require its first stopped CPU state')
 command=dict(operation=a.operation)
 if a.operation=='resume':
  if a.chunks is None or not 1<=a.chunks<=128:p.error('Resume requires --chunks 1..128')
  if not a.report_name:p.error('Resume requires a unique --report-name')
  command.update(chunks=a.chunks,report_name=a.report_name)
 elif a.operation=='snapshot':
  if not a.report_name:p.error('Snapshot requires a unique --report-name')
  command['report_name']=a.report_name
 elif a.operation=='inspect':
  if not a.address:p.error('Inspect requires --address')
  command.update(address=a.address,write=a.write)
  if a.size:command['size']=a.size
 name=f'{time.time_ns():020d}-{uuid.uuid4().hex[:8]}.json';target=control/'inbox'/name;atomic_json(target,command)
 response=control/'responses'/name;deadline=time.monotonic()+a.wait
 while a.wait and time.monotonic()<deadline:
  if response.exists():print(json.dumps(read_json(response),indent=2));return
  time.sleep(.05)
 print(json.dumps(dict(queued=True,command=name,response=str(response))))
if __name__=='__main__':main()
