import sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/clkregim_drv.dll');print([(e.name.decode() if e.name else e.ordinal,hex(e.address)) for e in p.DIRECTORY_ENTRY_EXPORT.symbols]);cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
for e in p.DIRECTORY_ENTRY_EXPORT.symbols:
 if e.name and b'IOControl' in e.name:
  for i in cs.disasm(p.get_data(e.address&~1,750),e.address&~1):print(hex(i.address),i.mnemonic,i.op_str)
