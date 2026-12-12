from pathlib import Path
import sys,json,subprocess,tempfile,time,uuid
root=Path.cwd();tag='live-rpc-'+uuid.uuid4().hex;reports=[tag+'-initial.json',tag+'-resume.json',tag+'-pause.json'];created=[]
sys.path.insert(0,str(root/'work'))
from control_files import read_json
with tempfile.TemporaryDirectory(dir=root/'work',prefix='live-control-test-') as temp:
 temp=Path(temp).resolve();assert temp.parent==(root/'work').resolve();control=temp/'control';log=temp/'worker.log'
 with log.open('w') as stream:
  child=subprocess.Popen([sys.executable,str(root/'work/live_probe_worker.py'),'--control-directory',str(control),'--checkpoint-directory',str(temp/'checkpoints'),'--probe-source',str(root/'work/test_live_probe_fixture.py'),'--','--report-name',reports[0]],stdout=stream,stderr=subprocess.STDOUT,cwd=root)
  def until(test,timeout=15):
   end=time.monotonic()+timeout
   while time.monotonic()<end:
    if child.poll() is not None:raise AssertionError('Worker exited: '+log.read_text()[-2000:])
    try:r=test()
    except (FileNotFoundError,json.JSONDecodeError):r=False
    if r:return r
    time.sleep(.01)
   raise AssertionError('Timed out; log: '+log.read_text()[-1500:])
  def state():return read_json(control/'status.json')
  def command(name,body):
   path=control/'inbox'/name;tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(body));tmp.replace(path)
  def response(name):return until(lambda:json.loads((control/'responses'/name).read_text()))
  try:
   until(lambda:state()['state']=='idle');initial=json.loads((root/'outputs/bootloader/analysis'/reports[0]).read_text());assert initial['r0']==10;created.append(reports[0])
   command('01-resume.json',dict(operation='resume',chunks=1,report_name=reports[1]));r=response('01-resume.json');assert r['ok'],r;created.append(reports[1]);result=json.loads((root/'outputs/bootloader/analysis'/reports[1]).read_text());assert result['r0']==5010 and result['kernel_instruction_estimate']==10020 and result['sentinel']=='KEEP';assert json.loads((root/'outputs/bootloader/analysis'/reports[0]).read_text())==initial
   command('02-reload.json',dict(operation='reload_adapters'));assert response('02-reload.json')['ok']
   command('03-resume.json',dict(operation='resume',chunks=128,report_name=reports[2]));until(lambda:state()['state']=='running');(control/'pause.request').write_text('user pause control')
   paused=response('03-resume.json');assert paused['ok'] and paused['result']['stop_reason']=='Live probe paused by user request',paused;created.append(reports[2]);until(lambda:state()['state']=='paused');checkpoint=json.loads((root/'outputs/bootloader/analysis'/reports[2]).read_text());assert checkpoint['sentinel']=='KEEP' and checkpoint['live_continuation']['cpu_state_retained']
   command('04-blocked.json',dict(operation='resume',chunks=1,report_name=tag+'-must-not-exist.json'));assert not response('04-blocked.json')['ok']
   saved=until(lambda:state().get('last_checkpoint'));assert Path(saved['path']).is_file(),state()
   assert 'checkpoint_error' not in state(),state()
   command('05-close.json',dict(operation='close'));child.wait(timeout=10);assert child.returncode==0
  finally:
   if child.poll() is None:child.terminate();child.wait(timeout=10)
for name in created:
 p=(root/'outputs/bootloader/analysis'/name).resolve();assert p.parent==(root/'outputs/bootloader/analysis').resolve() and p.name.startswith(tag);p.unlink()
(root/'outputs/verification/live-worker-native-controls.json').write_text(json.dumps(dict(passed=True,native_register_ram_continuation=True,original_report_immutable=True,cooperative_pause_saved_fresh_report=True,resume_while_paused_rejected=True,clean_close=True),indent=2));print('Live worker native resume, reload, immutable report, active pause and close passed')
