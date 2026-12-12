"""Restore a durable checkpoint into a NEW paused, storage-monitored worker."""
import sys,subprocess,time
from pathlib import Path
from control_files import read_json
from process_health import process_alive
ROOT=Path(__file__).resolve().parents[1]
guard=ROOT/'outputs/verification/current-storage-guard.json'
if guard.exists():
 pid=read_json(guard).get('child_pid');alive=process_alive(pid)
 # Windows may reuse the saved PID after a reboot, including for protected
 # system services. A positively identified non-Python process is not our CPU.
 if alive is not False and sys.platform=='win32' and type(pid) is int and pid>0:
  result=subprocess.run(['powershell','-NoProfile','-Command',f'(Get-Process -Id {pid} -ErrorAction Stop).ProcessName'],capture_output=True,text=True)
  if result.returncode==0 and result.stdout.strip().lower() not in ('python','pythonw'):alive=False
 if alive is not False:raise SystemExit('An existing worker may still be alive; refusing a duplicate restored CPU')
latest=read_json(ROOT/'outputs/checkpoints/latest.json');path=Path(latest['path']).resolve()
from checkpoint_codec import sha_file
if sha_file(path)!=latest['sha256']:raise SystemExit('Latest checkpoint hash mismatch')
name=f'efi-restored-{time.time_ns()}.json'
raise SystemExit(subprocess.call([sys.executable,str(ROOT/'work/run_monitored_probe.py'),'--live','--restore-checkpoint',str(path),'--report-name',name],cwd=ROOT))
