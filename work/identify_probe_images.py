import json,sys,struct
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
p=json.loads(Path('outputs/bootloader/analysis/efi-donor-storage-probe.json').read_text())
print('images',p['mapped_pe_images'])
print('protocols',[(r['service'],r.get('protocol_guid'),r.get('status')) for r in p['requests'] if r['service'].endswith('LocateProtocol')])
print('last services',[(r['service'],r.get('protocol_guid'),r.get('status')) for r in p['requests'][-30:]])
for f in Path('outputs/extracted/lumia520-efiesp').rglob('*'):
 if not f.is_file():continue
 try:
  pe=pefile.PE(str(f),fast_load=True)
  for item in p['mapped_pe_images']:
   if pe.OPTIONAL_HEADER.SizeOfImage==item['image_size'] and pe.OPTIONAL_HEADER.AddressOfEntryPoint==int(item['entry_rva'],16): print('MATCH',item['base'],str(f))
 except pefile.PEFormatError:pass
