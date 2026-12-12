import sys,time,json,tempfile,os
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'work');import run_monitored_probe as guard
from types import SimpleNamespace
with tempfile.TemporaryDirectory(dir='work',prefix='failed-guard-test-') as folder:
 root=Path(folder).resolve()
 for name in ['work','outputs/verification','outputs/bootloader/analysis','outputs/firmware-backups']:(root/name).mkdir(parents=True,exist_ok=True)
 backup=root/'outputs/firmware-backups/keep.bin';backup.write_bytes(b'KEEP')
 class Child:
  pid=12345
  def __init__(self,*args,**kwargs):
   report=root/'outputs/bootloader/analysis/control.json';report.write_text(json.dumps(dict(stop_reason='Historical successful checkpoint')));os.utime(report,(time.time()+1,time.time()+1));kwargs['stdout'].write('CONTROL FAILURE FIXTURE TRACEBACK\n')
  def poll(self):return 1
  def wait(self,**kwargs):return 1
 with patch.object(guard,'ROOT',root),patch.object(guard.shutil,'disk_usage',return_value=SimpleNamespace(free=20*1024**3)),patch.object(guard.subprocess,'Popen',Child),patch.object(sys,'argv',['guard','--report-name','control.json']):
  try:guard.main()
  except SystemExit as e:assert e.code==1
  else:raise AssertionError('Failed child reported success')
 state=json.loads((root/'outputs/verification/current-storage-guard.json').read_text())
 assert state['child_exit_code']==1 and not state['deleted'] and 'failed' in state['stop_reason'].lower()
 assert 'CONTROL FAILURE FIXTURE' in Path(state['diagnostic_log']).read_text() and backup.read_bytes()==b'KEEP'
print('PASS: failed worker log preserved even with a valid earlier report; failure status and backups preserved')
