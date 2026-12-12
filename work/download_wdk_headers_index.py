from pathlib import Path
import json,subprocess,urllib.parse,hashlib,warnings
warnings.filterwarnings('ignore',category=DeprecationWarning)
import msilib
base='https://download.microsoft.com/download/2/4/C/24CA7FB3-FF2E-4DB5-BA52-62A4399A4601/wdk/'
payloads=json.loads(Path('work/wdk8-payloads.json').read_text());p=payloads[0];out=Path('work/wdk8-payloads');out.mkdir(exist_ok=True);target=out/'wdk.msi'
url=base+urllib.parse.quote(p['FilePath'].replace('\\','/'))
subprocess.run(['C:/Program Files/Git/ucrt64/bin/curl.exe','-fLsS',url,'-o',str(target)],check=True)
assert hashlib.sha1(target.read_bytes()).hexdigest().upper()==p['Hash']
db=msilib.OpenDatabase(str(target.resolve()),msilib.MSIDBOPEN_READONLY)
def rows(sql):
 v=db.OpenView(sql);v.Execute(None);out=[]
 while True:
  rec=v.Fetch()
  if rec is None:break
  out.append([rec.GetString(i) for i in range(1,rec.GetFieldCount()+1)])
 return out
files=rows('SELECT `File`,`Component_`,`FileName`,`FileSize`,`Sequence` FROM `File`');media=rows('SELECT `DiskId`,`LastSequence`,`Cabinet` FROM `Media`');components=rows('SELECT `Component`,`Directory_` FROM `Component`');directories=rows('SELECT `Directory`,`Directory_Parent`,`DefaultDir` FROM `Directory`')
Path('work/wdk8-msi-tables.json').write_text(json.dumps(dict(files=files,media=media,components=components,directories=directories),indent=2))
for file in files:
 if any(word in file[2].lower() for word in ['ntddk.h','wdm.h','ntoskrnl.lib','armddk.h']):
  cab=next(m[2] for m in media if int(file[4])<=int(m[1]));print(file,'cab',cab)
