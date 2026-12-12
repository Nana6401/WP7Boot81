import sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HalExtQ8660Timers.dll')
for start,n in [(0x121c,0x160),(0x1310,0x80)]:
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,n),start):print(hex(i.address),i.mnemonic,i.op_str)
