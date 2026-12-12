from pathlib import Path
import sys,json
sys.path.insert(0,'work/analysis-deps')
from Registry import Registry
r=Registry.Registry('outputs/extracted/lumia520-efiesp/EFI/Microsoft/Boot/BCD')
objects=[]
for obj in r.open('Objects').subkeys():
 elements=[]
 try:
  for elem in obj.subkey('Elements').subkeys():
   for v in elem.values():
    data=v.value();item=dict(type=elem.name(),name=v.name(),data=data.hex() if isinstance(data,bytes) else data)
    if isinstance(data,bytes):
     try:item['text']=data.decode('utf-16-le').rstrip('\0')
     except UnicodeError:pass
    elements.append(item)
 except Registry.RegistryKeyNotFoundException:pass
 objects.append(dict(id=obj.name(),elements=elements))
Path('outputs/bootloader/analysis/donor-bcd.json').write_text(json.dumps(objects,indent=2))
for obj in objects:
 print(obj['id'],[(e['type'],e.get('text',e['data'])) for e in obj['elements'] if e['type'] in ['12000002','12000004','24000001','24000002','23000003']])
p=json.loads(Path('outputs/bootloader/analysis/efi-donor-storage-probe.json').read_text())
for t in p['mobile_trace'][-85:]:print(t)
