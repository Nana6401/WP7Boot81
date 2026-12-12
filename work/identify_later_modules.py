import json,sys
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
p=json.loads(Path('outputs/bootloader/analysis/efi-parent-disk-v2-probe.json').read_text());targets={i['image_size']:i for i in p['mapped_pe_images']}
for f in Path('outputs/extracted/lumia520-mainos/Windows/System32').glob('*'):
 if not f.is_file() or f.suffix.lower() not in ['.dll','.exe','.sys']:continue
 try:
  pe=pefile.PE(str(f),fast_load=True);size=pe.OPTIONAL_HEADER.SizeOfImage
  if size in targets and pe.OPTIONAL_HEADER.AddressOfEntryPoint==int(targets[size]['entry_rva'],16):print(targets[size]['base'],f)
 except pefile.PEFormatError:pass
