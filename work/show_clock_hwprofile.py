import sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/qcomv1_hw.dll');print(hex(p.OPTIONAL_HEADER.ImageBase))
for e in p.DIRECTORY_ENTRY_EXPORT.symbols:
 if e.name and e.name==b'hw_chipset':
  print(hex(e.address))
  for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(e.address&~1,240),e.address&~1):print(hex(i.address),i.mnemonic,i.op_str)
p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/clkregim_drv.dll')
for start in [0x6f2c,0xf2ec,0x2230]:
 print('clock',hex(start))
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,150),start):print(hex(i.address),i.mnemonic,i.op_str)
