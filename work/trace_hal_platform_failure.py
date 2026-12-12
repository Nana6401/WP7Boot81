import sys,struct
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL')
for start,size in [(0xb2c0,0x140),(0x130bc,0x70)]:
 print('START',hex(start))
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,size),start):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
print('literals',[(hex(a),hex(struct.unpack('<I',p.get_data(a,4))[0])) for a in range(0x11c0c,0x11c18,4)])
