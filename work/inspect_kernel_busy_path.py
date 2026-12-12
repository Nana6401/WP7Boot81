import sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe')
for start,size in [(0xfa3b8,0x54),(0x2de970,0x90),(0x37370,0x60)]:
 print('START',hex(start))
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,size),start):print(hex(i.address),i.mnemonic,i.op_str)
