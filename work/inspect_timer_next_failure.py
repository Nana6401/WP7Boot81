import json,sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
s=json.load(open('outputs/driver-port/cpu-experiments/hal-public-symbols.json'))
for x in s:
 if 0x9900<=x['rva']<=0x9c00:print(hex(x['rva']),x['name'])
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL')
for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(0x99a0,0xc0),0x99a0):print(hex(i.address),i.mnemonic,i.op_str)
