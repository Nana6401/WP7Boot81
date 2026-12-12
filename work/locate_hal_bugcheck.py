import sys,struct
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL');print('hal',hex(p.OPTIONAL_HEADER.ImageBase),hex(p.OPTIONAL_HEADER.SizeOfImage));print('exports',[(e.name.decode(),hex(e.address)) for e in p.DIRECTORY_ENTRY_EXPORT.symbols if e.name and ('Init' in e.name.decode() or 'Acpi' in e.name.decode())])
b=p.get_memory_mapped_image();pattern=bytes.fromhex('fede');# Locate the actual post-call signature from the runtime trace.
needle=bytes.fromhex('012b39f48fab022b39f48aab')
for offset in range(len(b)):
 if b.startswith(needle,offset):
  print('match',hex(offset),'loadedbase',hex(0x80c23c16-offset))
  for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(offset-70,130),offset-70):print(hex(i.address),i.mnemonic,i.op_str)
