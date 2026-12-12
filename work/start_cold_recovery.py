"""Preserve historical guard, then start a new counted CPU with explicit profile."""
import sys,json,subprocess,shutil
from pathlib import Path
from process_health import process_alive
root=Path(__file__).resolve().parents[1]
guard=root/'outputs/verification/current-storage-guard.json';old=json.loads(guard.read_text())
if process_alive(old.get('child_pid')) is not False:raise SystemExit('Prior worker is not verified absent; refusing duplicate boot')
archive=root/'outputs/verification/lost-worker-storage-guard-20261120.json'
if archive.exists():raise SystemExit('Recovery was already started; review its state instead')
shutil.copy2(guard,archive)
args=list(old['probe_arguments'])
for flag,value in [('--report-name','efi-cold-platform-initial-20261120.json'),('--kernel-chunks','4'),('--max-native-faults','2048')]:args[args.index(flag)+1]=value
args.append('--donor-virtual-platform')
print('Starting a NEW CPU from boot, instruction count resets; historical 1.420 billion CPU is not restored',flush=True)
raise SystemExit(subprocess.call([sys.executable,str(root/'work/run_monitored_probe.py'),'--live',*args],cwd=root))
