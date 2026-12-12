import sys,json
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
r=json.load(open('outputs/bootloader/analysis/efi-cpu-vfp-access-experiment.json'));base=int(r['kernel_entry']['image_base'],16);pc=int(r['pc'],16);rva=pc-base;print('base',hex(base),'stopped RVA',hex(rva));p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe')
for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(rva-14,64),rva-14):print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
print('vfp',r.get('firmware_vfp_access'))
