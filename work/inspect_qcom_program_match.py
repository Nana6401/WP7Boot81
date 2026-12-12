import sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HalExtQ8660Timers.dll')
for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(0x10c0,0x140),0x10c0):print(hex(i.address),i.mnemonic,i.op_str)
