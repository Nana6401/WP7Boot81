import json,sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=json.load(open('outputs/bootloader/analysis/efi-debug-disabled-experiment.json'));keys=['stop_reason','pc','debug_disabled_experiment','kernel_debug_events','faults'];print(json.dumps({k:p.get(k) for k in keys},indent=2));base=int(p['kernel_entry']['image_base'],16);pc=int(p['pc'],16);print('kernel base',hex(base),'PC RVA',hex(pc-base));print('last blocks',p['kernel_blocks'][-6:])
pe=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');rva=pc-base
if 0<=rva<pe.OPTIONAL_HEADER.SizeOfImage:
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(pe.get_data(rva,32),rva):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
