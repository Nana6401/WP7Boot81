import sys,struct
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/clkregim_drv.dll')
for selector in [16,17]:
 start=0x1996+2*struct.unpack('<H',p.get_data(0x1996+selector*2,2))[0];print('selector',selector,hex(start))
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,94),start):print(hex(i.address),i.mnemonic,i.op_str)
