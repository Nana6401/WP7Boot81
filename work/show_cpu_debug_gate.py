import sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe')
for start,size in [(0x12bff0,0x30),(0xe3b80,0x130)]:
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,size),start):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
