import sys,json,time,tempfile,subprocess,uuid,threading
from pathlib import Path
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'work'))
from control_files import read_json,atomic_json
tag='host-error-retention-'+uuid.uuid4().hex[:8];reports=[tag+'-initial.json',tag+'-continued.json']
with tempfile.TemporaryDirectory(dir=ROOT/'work',prefix='host-error-retention-') as folder:
 control=Path(folder)/'control';log=Path(folder)/'worker.log'
 with log.open('w') as stream:
  child=subprocess.Popen([sys.executable,str(ROOT/'work/live_probe_worker.py'),'--control-directory',str(control),'--probe-source',str(ROOT/'work/test_live_probe_fixture.py'),'--','--report-name',reports[0]],cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
  def until(test,timeout=15):
   deadline=time.monotonic()+timeout
   while time.monotonic()<deadline:
    if child.poll() is not None:raise AssertionError(log.read_text()[-3000:])
    try:result=test()
    except (FileNotFoundError,json.JSONDecodeError):result=False
    if result:return result
    time.sleep(.02)
   raise AssertionError('Timed out: '+log.read_text()[-3000:])
  def send(name,command):atomic_json(control/'inbox'/name,command)
  try:
   until(lambda:read_json(control/'status.json')['state']=='idle')
   ready=threading.Event();release=threading.Event()
   def hold_reader():
    with (control/'status.json').open('r'):ready.set();release.wait(10)
   holder=threading.Thread(target=hold_reader);holder.start();assert ready.wait(2)
   send('01-inspect.json',dict(operation='inspect',address=0x10080,size=4));time.sleep(3.5)
   assert (control/'last-control-error.json').exists(),log.read_text()[-2000:]
   release.set();holder.join()
   until(lambda:read_json(control/'status.json')['state']=='host_error')
   assert child.poll() is None and read_json(control/'status.json')['estimated_kernel_instructions']==20
   send('02-resume.json',dict(operation='resume',chunks=1,report_name=reports[1]))
   response=until(lambda:read_json(control/'responses/02-resume.json'));assert response['ok'],response
   result=read_json(ROOT/'outputs/bootloader/analysis'/reports[1]);assert result['kernel_instruction_estimate']==10020 and result['r0']==5010 and result['sentinel']=='KEEP'
   send('03-close.json',dict(operation='close'));child.wait(timeout=15);assert child.returncode==0
  finally:
   if child.poll() is None:child.terminate();child.wait(timeout=15)
   for name in reports:
    path=ROOT/'outputs/bootloader/analysis'/name
    if path.exists():path.unlink()
print('PASS: sustained Windows status lock produced host_error while retaining CPU/RAM; same CPU resumed from 20 to 10020 native instructions')
