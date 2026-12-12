"""Run only this project's probe with session-scoped storage monitoring/cleanup."""
from pathlib import Path
import sys,subprocess,time,json,shutil,uuid
from control_files import atomic_json
ROOT=Path(__file__).resolve().parents[1]
WARNING=10*1024**3;FLOOR=8*1024**3
def main():
 args=sys.argv[1:]
 live='--live' in args
 if live:args.remove('--live')
 if '--report-name' not in args:raise SystemExit('A separate report name is required')
 report_name=args[args.index('--report-name')+1]
 restore=None
 if '--restore-checkpoint' in args:
  if not live:raise SystemExit('Checkpoint restore requires --live')
  index=args.index('--restore-checkpoint');restore=args[index+1];del args[index:index+2]
 if Path(report_name).name!=report_name:raise SystemExit('Invalid report basename')
 session=(ROOT/'work'/('continuation-2026-11-17-'+uuid.uuid4().hex[:8])).resolve();session.mkdir()
 work=(ROOT/'work').resolve();assert work in session.parents
 log=session/'probe.stdout.log';summary_path=ROOT/'outputs/verification/current-storage-guard.json'
 start=time.time();free=shutil.disk_usage(ROOT).free
 state=dict(session_directory=str(session),created_files=[str(log)],free_start_bytes=free,free_min_bytes=free,free_max_bytes=free,warning_bytes=WARNING,stop_floor_bytes=FLOOR,samples=[],deleted=[],stop_reason=None,report_name=report_name)
 command=[sys.executable,str(ROOT/'work/probe_efi_entry.py'),*args]
 if live:
  control=session/'control';state['live_control_directory']=str(control)
  command=[sys.executable,str(ROOT/'work/live_probe_worker.py'),'--control-directory',str(control),'--',*args]
  if restore:command=[sys.executable,str(ROOT/'work/live_probe_worker.py'),'--control-directory',str(control),'--restore-checkpoint',restore,'--restored-report-name',report_name]
 state['probe_arguments']=args
 def save():
  atomic_json(summary_path,state)
 def cleanup_closed(exclude=()):
  for target in session.iterdir():
   resolved=target.resolve()
   if session not in resolved.parents or resolved in exclude or not resolved.is_file():continue
   if not (resolved.name.endswith('.tmp') or resolved.name.endswith('.stdout.log')):continue
   n=resolved.stat().st_size;resolved.unlink();state['deleted'].append(dict(path=str(resolved),bytes=n))
 save();print('STORAGE_GUARD '+json.dumps(dict(session=str(session),free_gib=round(free/1024**3,2),minimum_free_gib=8)),flush=True)
 if free<FLOOR:state['stop_reason']='Insufficient free space before run';save();raise SystemExit(state['stop_reason'])
 with log.open('w',encoding='utf-8') as output:
  child=subprocess.Popen(command,cwd=ROOT,stdout=output,stderr=subprocess.STDOUT)
  state['child_pid']=child.pid
  while child.poll() is None:
   free=shutil.disk_usage(ROOT).free;state['free_min_bytes']=min(state['free_min_bytes'],free);state['free_max_bytes']=max(state['free_max_bytes'],free);state['samples'].append(dict(elapsed_seconds=round(time.time()-start,1),free_bytes=free))
   if free<WARNING:cleanup_closed(exclude=(log,));free=shutil.disk_usage(ROOT).free
   if free<FLOOR:
    state['stop_reason']='Stopped this probe to preserve 8 GiB free';child.terminate();child.wait(timeout=30);break
   save();time.sleep(2)
  state['child_exit_code']=child.wait()
 # Only remove the duplicate stdout log after the child and its file handle close.
 report=ROOT/'outputs/bootloader/analysis'/report_name
 if live and (control/'status.json').exists():
  live_state=json.loads((control/'status.json').read_text());state['live_final_state']=live_state
  latest=live_state.get('last_report')
  if isinstance(latest,str) and Path(latest).name==latest:
   candidate=(ROOT/'outputs/bootloader/analysis'/latest).resolve()
   if candidate.parent==(ROOT/'outputs/bootloader/analysis').resolve():report=candidate
 state['final_report_name']=report.name
 if report.is_file() and report.stat().st_mtime>=start:
  state['probe_stop_reason']=json.loads(report.read_text())['stop_reason']
  if state['child_exit_code']==0:cleanup_closed()
  else:state['diagnostic_log']=str(log)
 else:
  state['diagnostic_log']=str(log)
 state['free_end_bytes']=shutil.disk_usage(ROOT).free
 state['free_min_bytes']=min(state['free_min_bytes'],state['free_end_bytes']);state['free_max_bytes']=max(state['free_max_bytes'],state['free_end_bytes'])
 state['elapsed_seconds']=round(time.time()-start,1);state['stop_reason']=state['stop_reason'] or ('Probe failed; diagnostic log preserved' if state['child_exit_code'] else 'Probe completed');save()
 archive=summary_path.with_name(session.name+'.json');archive.write_text(json.dumps(state,indent=2))
 print('STORAGE_RESULT '+json.dumps({k:state.get(k) for k in ['stop_reason','probe_stop_reason','child_exit_code','free_min_bytes','free_end_bytes','diagnostic_log']}),flush=True)
 if state['child_exit_code']:raise SystemExit(state['child_exit_code'])
if __name__=='__main__':main()
