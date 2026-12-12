import json,sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=json.load(open('outputs/bootloader/analysis/efi-kernel-acpi-corrected-experiment.json'));print(json.dumps({k:p.get(k) for k in ['stop_reason','pc','kernel_chunk_progress','kernel_debug_events','faults']},indent=2));base=int(p['kernel_entry']['image_base'],16);print('base',hex(base),'rva',hex(int(p['pc'],16)-base));print('blocks',p['kernel_blocks'][-10:])
pe=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');rva=int(p['pc'],16)-base
if 0<=rva<pe.OPTIONAL_HEADER.SizeOfImage:
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(pe.get_data(rva,48),rva):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)

