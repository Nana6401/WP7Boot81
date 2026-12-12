from pathlib import Path
import xml.etree.ElementTree as E,json
r=E.parse('work/wdk8-bootstrap/0').getroot();payloads={x.attrib['Id']:x.attrib for x in r if x.tag.endswith('Payload')}
for p in r.iter():
 if p.tag.endswith('MsiPackage') and 'WindowsDriverKit' in p.attrib.get('Id',''):
  refs=[x.attrib['Id'] for x in p if x.tag.endswith('PayloadRef')]
  print('package',p.attrib['Id'],'payloads',len(refs),'bytes',sum(int(payloads[x].get('FileSize',0)) for x in refs))
  print(payloads[refs[0]])
  Path('work/wdk8-payloads.json').write_text(json.dumps([payloads[x] for x in refs],indent=2))
  for x in refs:
   if payloads[x]['FilePath'].endswith('.msi'):print('MSI',payloads[x])
try:import msilib;print('msilib available')
except ImportError:print('msilib not available')
