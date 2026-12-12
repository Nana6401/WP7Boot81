import sys,json,tempfile,os,time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import run_monitored_probe as guard
workspace=Path(__file__).resolve().parents[1];results=[]
for free_gib in [32,9,7,"drop"]:
 with tempfile.TemporaryDirectory(dir=workspace/'work',prefix='guard-control-') as temp:
  root=Path(temp).resolve();assert (workspace/'work').resolve() in root.parents
  for name in ['work','outputs/verification','outputs/bootloader/analysis','outputs/firmware-backups']:(root/name).mkdir(parents=True,exist_ok=True)
  original=root/'outputs/firmware-backups/keep.bin';original.write_bytes(b'preserve')
  launches=[];terminations=[];usage_calls=[]
  def usage(path):
   usage_calls.append(path);gib=(32 if len(usage_calls)==1 else 7) if free_gib=="drop" else free_gib
   return SimpleNamespace(free=gib*1024**3)
  class Child:
   pid=12345
   def __init__(self,*args,**kwargs):
    launches.append(args);self.polls=0
    (root/'outputs/bootloader/analysis/control.json').write_text(json.dumps({'stop_reason':'Control completed'}))
    os.utime(root/'outputs/bootloader/analysis/control.json',(time.time()+1,time.time()+1))
    kwargs['stdout'].write('Duplicate output\n')
   def poll(self):self.polls+=1;return None if self.polls==1 else 0
   def wait(self,**kwargs):return 0
   def terminate(self):terminations.append(True)
  with patch.object(guard,'ROOT',root),patch.object(guard.shutil,'disk_usage',side_effect=usage),patch.object(guard.subprocess,'Popen',Child),patch.object(guard.time,'sleep',lambda n:None),patch.object(sys,'argv',['guard','--report-name','control.json']):
   try:guard.main();stopped=False
   except SystemExit as e:assert free_gib==7;stopped=True
  assert bool(launches)==(free_gib!=7) and stopped==(free_gib==7)
  assert original.read_bytes()==b'preserve'
  state=json.loads((root/'outputs/verification/current-storage-guard.json').read_text())
  if free_gib!=7:
   assert not list(root.glob('work/continuation-*/*.stdout.log'))
   assert state['deleted'] and state['free_min_bytes']==(7 if free_gib=='drop' else free_gib)*1024**3
  assert bool(terminations)==(free_gib=='drop')
  results.append(dict(free_gib=free_gib,started=bool(launches),backups_preserved=True,closed_log_removed=bool(state['deleted'])))
(workspace/'outputs/verification/storage-guard-tests.json').write_text(json.dumps(dict(passed=True,cases=results),indent=2));print('Storage guard controls passed')
