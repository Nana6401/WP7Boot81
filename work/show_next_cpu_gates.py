import sys,json
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe')
for start,size in [(0x2391ae,0x180),(0x23a8d0,0x50)]:
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,size),start):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
