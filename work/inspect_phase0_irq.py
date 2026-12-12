import sys,json
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL')
for start,size in [(0x86f8,0x140),(0xa184,0xb0)]:
 print('START',hex(start))
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,size),start):print(hex(i.address),i.mnemonic,i.op_str)
