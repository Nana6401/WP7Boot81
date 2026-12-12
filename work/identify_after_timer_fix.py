import json,sys
sys.path.insert(0,'work/analysis-deps');import pefile
from capstone import *
r=json.load(open('outputs/bootloader/analysis/efi-qcom-percpu-timers-experiment.json'));base=int(r['hal_acpi_state']['image_base'],16);lr=int(r['kernel_stop_state']['registers']['lr'],16)&~1;rva=lr-base;s=json.load(open('outputs/driver-port/cpu-experiments/hal-public-symbols.json'));print('HAL',hex(base),'caller',hex(rva),[x for x in s if x['rva']<=rva][-2:]);p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL')
for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(rva-44,64),rva-44):print(hex(i.address),i.mnemonic,i.op_str)
print('banks',r['qcom_timer_model']['banks']);print('gic errors',[x for x in r['gic_register_model']['accesses'] if 'error' in x])
