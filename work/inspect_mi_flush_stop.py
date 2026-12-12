import json,sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe')
for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(0x5a860,0x60),0x5a860):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
