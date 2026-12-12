import sys,struct
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/Boot/winload.efi');cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
for a,n in [(0x420e8,132),(0x2e6f0,320),(0x44850,144)]:
 print('START',hex(a))
 for i in cs.disasm(p.get_data(a,n),a):print(hex(i.address),i.mnemonic,i.op_str)
print('literals',p.get_data(0x42150,32).hex())
