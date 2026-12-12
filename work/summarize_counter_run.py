import json,sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
p=json.load(open('outputs/bootloader/analysis/efi-kernel-counter-experiment.json'));print(json.dumps({k:p.get(k) for k in ['stop_reason','pc','cycle_counter_model','yield_hint_emulation','faults','kernel_debug_events','kernel_stop_state']},indent=2)[:6200]);print('chunks',len(p['kernel_chunk_progress']));print('HAL',p.get('hal_acpi_state'));print('last blocks',p['kernel_blocks'][-8:]);base=int(p['kernel_entry']['image_base'],16);rva=int(p['pc'],16)-base;print('rva',hex(rva));pe=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe')
if 0<=rva<pe.OPTIONAL_HEADER.SizeOfImage:
 for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(pe.get_data(rva,32),rva):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
