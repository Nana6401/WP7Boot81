from pathlib import Path
import sys,json
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
lines=[]
for name in ['clkregim.dll','clkregim_drv.dll','DALConfig.dll']:
 p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/'+name);lines.append(name+' base '+hex(p.OPTIONAL_HEADER.ImageBase))
 if hasattr(p,'DIRECTORY_ENTRY_EXPORT'):
  for e in p.DIRECTORY_ENTRY_EXPORT.symbols:
   n=e.name.decode() if e.name else '#'+str(e.ordinal)
   if 'uart' in n.lower():
    lines.append(n+' RVA '+hex(e.address))
    for i in cs.disasm(p.get_data(e.address&~1,128),e.address&~1):lines.append(f'{i.address:08x} {i.mnemonic} {i.op_str}')
 if hasattr(p,'DIRECTORY_ENTRY_IMPORT'):lines.append('imports '+str([(d.dll.decode(),len(d.imports)) for d in p.DIRECTORY_ENTRY_IMPORT]))
Path('outputs/driver-port/uart/clock-export-disassembly.txt').write_text('\n'.join(lines));print('\n'.join(lines)[:10000])
