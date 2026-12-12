from pathlib import Path
import sys,json
sys.path.insert(0,'work/analysis-deps');import pefile
for top in ['outputs/extracted/lumia520-mainos/Windows/System32/Boot','outputs/extracted/lumia520-efiesp/Windows/System32/Boot']:
 for f in Path(top).glob('*.efi'):
  try:
   pe=pefile.PE(str(f),fast_load=True)
   if pe.OPTIONAL_HEADER.SizeOfImage==978944:print('MATCH',f,hex(pe.OPTIONAL_HEADER.AddressOfEntryPoint))
  except pefile.PEFormatError:pass
p=json.loads(Path('outputs/bootloader/analysis/efi-donor-disk-probe.json').read_text());print('reads offsets',sorted(set(r.get('backing_byte_offset') for r in p['requests'] if r['service']=='BlockIO.ReadBlocks')))
