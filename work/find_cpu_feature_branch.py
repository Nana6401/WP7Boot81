import sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB);cs.detail=True
items=list(cs.disasm(p.get_data(0x238e00,0x1b10),0x238e00))
for index,i in enumerate(items):
 if i.mnemonic.startswith('b') and '0x23a8fa' in i.op_str:
  for j in items[max(0,index-12):index+2]:print(hex(j.address),j.mnemonic,j.op_str)
