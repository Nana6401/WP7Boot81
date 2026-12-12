import sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/clkregim_drv.dll')
for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(0x1980,720),0x1980):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
