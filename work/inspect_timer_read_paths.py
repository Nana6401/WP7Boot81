import sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL')
for start,size in [(0xe4e8,0x40),(0xd32c,0x70),(0x8c18,0x110)]:
 print('START',hex(start))
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,size),start):print(hex(i.address),i.mnemonic,i.op_str)
