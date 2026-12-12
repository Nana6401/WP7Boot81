"""Short boot to obtain real state for checkpoint validation, never an auto replay."""
import sys,time,subprocess,shutil
from pathlib import Path
from control_files import read_json
from process_health import process_alive
ROOT=Path(__file__).resolve().parents[1];guard=ROOT/'outputs/verification/current-storage-guard.json';old=read_json(guard)
if process_alive(old.get('child_pid')) is not False:raise SystemExit('Worker still alive; use its paused state instead')
tag=str(time.time_ns());shutil.copy2(guard,ROOT/'outputs/verification'/('pre-checkpoint-pilot-'+tag+'.json'))
args=list(old['probe_arguments'])
for key,value in [('--report-name','efi-checkpoint-pilot-'+tag+'.json'),('--kernel-chunks','4')]:args[args.index(key)+1]=value
raise SystemExit(subprocess.call([sys.executable,str(ROOT/'work/run_monitored_probe.py'),'--live',*args],cwd=ROOT))
