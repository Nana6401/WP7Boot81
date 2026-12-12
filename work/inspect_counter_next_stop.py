import sys,json
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
s=json.load(open('outputs/driver-port/cpu-experiments/hal-public-symbols.json'));print([r for r in s if r['rva']<=0x8cba][-2:]);p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL')
for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(0x8cb0,28),0x8cb0):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
