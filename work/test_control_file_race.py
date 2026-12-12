import os,sys,time,tempfile,threading,json
from pathlib import Path
sys.path.insert(0,'work')
from control_files import atomic_text
with tempfile.TemporaryDirectory(dir='work',prefix='control-file-race-') as folder:
 target=Path(folder)/'status.json';target.write_text('{}');ready=threading.Event()
 def reader():
  with target.open('r') as stream:ready.set();time.sleep(.15);assert stream.read()=='{}'
 reader_thread=threading.Thread(target=reader);reader_thread.start();assert ready.wait(2)
 raw_failure=False;raw=Path(folder)/'raw.tmp';raw.write_text('raw')
 try:os.replace(raw,target)
 except PermissionError:raw_failure=True
 reader_thread.join()
 target.write_text('{}');ready.clear();reader_thread=threading.Thread(target=reader);reader_thread.start();assert ready.wait(2)
 retries=atomic_text(target,json.dumps({'state':'idle'}));reader_thread.join()
 assert json.loads(target.read_text())=={'state':'idle'}
 if os.name=='nt':assert raw_failure and retries>0
 print(json.dumps(dict(passed=True,windows_unretired_atomic_replace_can_fail=raw_failure,retries=retries,bounded_publication_succeeded=True)))
