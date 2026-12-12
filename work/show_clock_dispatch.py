import sys,struct
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/clkregim_drv.dll');base=p.OPTIONAL_HEADER.ImageBase
x=struct.unpack('<H',p.get_data(0x24ac+16*2,2))[0];target=0x24ac+x*2;print('IOCTL1398 target',hex(target))
for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(target,190),target):print(hex(i.address),i.mnemonic,i.op_str)
print('thunk',[(hex(i.address),i.mnemonic,i.op_str) for i in Cs(CS_ARCH_ARM,CS_MODE_ARM).disasm(p.get_data(0x10bf0,4),0x10bf0)])
print('imports',[(d.dll.decode(),[(hex(x.address-base),x.name.decode() if x.name else x.ordinal) for x in d.imports]) for d in p.DIRECTORY_ENTRY_IMPORT if d.dll.lower()==b'qcomv1_hw.dll'])
