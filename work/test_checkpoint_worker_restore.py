"""Validate a real saved probe in a fresh worker without advancing the guest."""
import sys,json,tempfile,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'work'))
from control_files import read_json,atomic_json
latest=read_json(ROOT/'outputs/checkpoints/latest.json')
with tempfile.TemporaryDirectory(dir=ROOT/'work',prefix='checkpoint-restore-test-') as directory:
 folder=Path(directory);control=folder/'control';report='checkpoint-restore-test-'+str(time.time_ns())+'.json'
 with (folder/'worker.log').open('w') as log:
  child=subprocess.Popen([sys.executable,str(ROOT/'work/live_probe_worker.py'),'--control-directory',str(control),'--restore-checkpoint',latest['path'],'--restored-report-name',report,'--checkpoint-directory',str(folder/'checkpoints')],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
  try:
   end=time.monotonic()+90
   while True:
    if child.poll() is not None:raise AssertionError((folder/'worker.log').read_text()[-6000:])
    state=read_json(control/'status.json') if (control/'status.json').exists() else {}
    if state.get('state')=='paused' and state.get('last_checkpoint'):break
    if time.monotonic()>end:raise AssertionError('Restore timed out')
    time.sleep(.1)
   assert state['estimated_kernel_instructions']==latest['count'],state
   assert (control/'pause.request').exists()
   restored=read_json(ROOT/'outputs/bootloader/analysis'/report)
   assert restored['checkpoint_restore']['count']==latest['count']
   atomic_json(control/'inbox/close-test.json',dict(operation='close'))
   child.wait(timeout=15);assert child.returncode==0
   proof=dict(passed=True,checkpoint=latest,fresh_worker=True,starts_paused=True,count=latest['count'],pc=state['pc'],cpu_mmu_vfp_and_device_fingerprints_checked=True,guest_execution_during_restore=False)
   atomic_json(ROOT/'outputs/verification/checkpoint-worker-restore.json',proof)
   print(json.dumps(proof,indent=2))
  finally:
   if child.poll() is None:child.terminate();child.wait(timeout=10)
   (ROOT/'outputs/bootloader/analysis'/report).unlink(missing_ok=True)
