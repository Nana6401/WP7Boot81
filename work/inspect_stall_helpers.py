import json,sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
s=json.load(open('outputs/driver-port/cpu-experiments/hal-public-symbols.json'))
for target in [0x26b8,0x26d0,0x6dd0]:print(hex(target),[r for r in s if r['rva']<=target][-1])
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL')
for start,n in [(0x26b8,44),(0x6dd0,48)]:
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(start,n),start):print(hex(i.address),i.mnemonic,i.op_str)
