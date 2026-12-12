import sys,struct
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL')
for a in [0xb2ec,0xb2f0]:print('literal',hex(a),hex(struct.unpack('<I',p.get_data(a,4))[0]))
for start,size in [(0xb2f4,0x120),(0x2e800,0x40)]:
 print('START',hex(start))
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,size),start):print(hex(i.address),i.mnemonic,i.op_str)
print([(e.name.decode(),hex(e.address)) for e in p.DIRECTORY_ENTRY_EXPORT.symbols if e.name and any(s in e.name.decode().lower() for s in ['timer','clock','counter','register'])])
