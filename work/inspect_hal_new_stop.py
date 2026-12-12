import json,sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
s=json.load(open('outputs/driver-port/cpu-experiments/hal-public-symbols.json'));rva=0x7364;print([r for r in s if r['rva']<=rva][-3:]);p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL')
for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(0x7328,110),0x7328):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
