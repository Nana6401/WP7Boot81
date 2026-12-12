import json,sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
s=json.load(open('outputs/driver-port/cpu-experiments/hal-public-symbols.json'));p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL')
for target in [0x989c,0x2e80c,0x1e960,0x1eaa0,0x1e99c,0x2b038]:
 candidates=[x for x in s if x['rva']<=target];r=candidates[-1];print(hex(target),r['name'],hex(target-r['rva']))
for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(0x989c,0x100),0x989c):print(hex(i.address),i.mnemonic,i.op_str)
