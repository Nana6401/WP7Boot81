from pathlib import Path
import json
results=[]
for dirname in ['lumia800-xip/fs/Windows','lumia800-imgfs-native/fs/Windows']:
 for path in (Path('outputs/extracted')/dirname).glob('*.rgu'):
  data=path.read_bytes()
  text=data.decode('utf-16') if data.startswith((b'\xff\xfe',b'\xfe\xff')) else data.decode('utf-8',errors='replace')
  lines=text.splitlines()
  for i,line in enumerate(lines):
   if any(word in line.lower() for word in ['qualcomm_uart.dll','msm7x00_sdhc.dll']):
    section='\n'.join(lines[max(0,i-8):i+16]);results.append(dict(file=str(path),line=i+1,text=section));print(path,i+1,section)
Path('outputs/driver-port/legacy-device-registry.json').write_text(json.dumps(results,indent=2))
