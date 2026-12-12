from pathlib import Path
import sys,struct,json
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
f=Path('outputs/extracted/lumia800-imgfs-native/fs/Windows/qualcomm_uart.dll');p=pefile.PE(str(f));print('base',hex(p.OPTIONAL_HEADER.ImageBase),'machine',hex(p.FILE_HEADER.Machine))
for export in p.DIRECTORY_ENTRY_EXPORT.symbols:
 if export.name in (b'COM_Init',b'COM_Write'):
  rva=export.address;print(export.name,hex(rva));cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB if rva&1 or p.FILE_HEADER.Machine==0x1c2 else CS_MODE_ARM)
  for i in cs.disasm(p.get_data(rva&~1,160),p.OPTIONAL_HEADER.ImageBase+(rva&~1)):print(hex(i.address),i.mnemonic,i.op_str)
print('imports',[(i.dll.decode(),[(x.name.decode() if x.name else '#'+str(x.ordinal),hex(x.address)) for x in i.imports]) for i in p.DIRECTORY_ENTRY_IMPORT if i.dll.lower()==b'clkregim.dll'])
