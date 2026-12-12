from pathlib import Path
import json,subprocess,hashlib,urllib.parse,shutil
base='https://download.microsoft.com/download/2/4/C/24CA7FB3-FF2E-4DB5-BA52-62A4399A4601/wdk/'
meta=next(p for p in json.loads(Path('work/wdk8-payloads.json').read_text()) if p['FilePath'].endswith('32a9c44b2398a6ce348c28bf79f74f37.cab'))
cab=Path('work/wdk8-payloads')/Path(meta['FilePath'].replace('\\','/')).name
subprocess.run(['C:/Program Files/Git/ucrt64/bin/curl.exe','-fLsS',base+urllib.parse.quote(meta['FilePath'].replace('\\','/')),'-o',str(cab)],check=True)
assert hashlib.sha1(cab.read_bytes()).hexdigest().upper()==meta['Hash']
subprocess.run(['C:/Program Files/7-Zip/7z.exe','x',str(cab),'-owork/wdk8-headers-raw','-y'],check=True,stdout=subprocess.DEVNULL)
t=json.loads(Path('work/wdk8-msi-tables.json').read_text());dirs={a:(b,c) for a,b,c in t['directories']};components=dict(t['components'])
def resolve(d):
 if not d or d=='TARGETDIR':return ''
 parent,name=dirs[d];name=name.split(':')[0].split('|')[-1];return resolve(parent)+('/'+name if name!='.' else '')
count=0
for f in t['files']:
 relative=resolve(components[f[1]])+'/'+f[2].split('|')[-1]
 if '/Include/km/' not in relative:continue
 source=Path('work/wdk8-headers-raw')/f[0]
 if source.exists():
  dest=Path('work/wdk8-include/km')/relative.split('/Include/km/',1)[1];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest);count+=1
print('Extracted',count,'official kernel headers; cabinet SHA-1 verified against signed setup manifest.')
