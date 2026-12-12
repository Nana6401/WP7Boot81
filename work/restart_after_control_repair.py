"""New CPU after verified worker loss; preserve evidence, use repaired control I/O."""
import sys,json,subprocess,shutil,uuid
from pathlib import Path
from process_health import process_alive
from control_files import read_json
root=Path(__file__).resolve().parents[1];guard=root/'outputs/verification/current-storage-guard.json';old=read_json(guard)
if process_alive(old['child_pid']) is not False:raise SystemExit('Prior worker is not confirmed absent')
tag=uuid.uuid4().hex[:8];archive=root/'outputs/verification'/('worker-exit-916m-guard-'+tag+'-20261120.json');shutil.copy2(guard,archive)
args=list(old['probe_arguments'])
for flag,value in [('--report-name','efi-control-repaired-cold-'+tag+'-20261120.json'),('--kernel-chunks','4'),('--max-native-faults','2048')]:args[args.index(flag)+1]=value
for flag in ['--donor-virtual-platform','--native-block-observer']:
 if flag not in args:args.append(flag)
print('NEW CPU; neither old RAM state nor the historical 916-million count is restored. Failed guard archived at '+str(archive),flush=True)
raise SystemExit(subprocess.call([sys.executable,str(root/'work/run_monitored_probe.py'),'--live',*args],cwd=root))
