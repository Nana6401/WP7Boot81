import sys,json,struct
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
from unicorn import *
from unicorn.arm_const import *
from capstone import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');base=p.OPTIONAL_HEADER.ImageBase;image=p.get_memory_mapped_image();u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(base,(len(image)+4095)&~4095);u.mem_write(base,image);u.mem_map(0x10000,0x10000);seen=[]
cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
def hook(uc,address,size,user):
 for i in cs.disasm(bytes(uc.mem_read(address,size)),address):
  assert not ('p14' in i.op_str),'Unexpected CP14 access with zero debug counts'
  seen.append(hex(address-base))
u.hook_add(UC_HOOK_CODE,hook);u.reg_write(UC_ARM_REG_SP,0x1f000);u.reg_write(UC_ARM_REG_LR,0x18001)
for reg in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]:u.reg_write(reg,0)
u.emu_start(base+0xb9b49,0x18000,count=300);assert u.reg_read(UC_ARM_REG_PC)==0x18000
Path('outputs/driver-port/cpu-experiments/zero-debug-register-programming-test.json').write_text(json.dumps(dict(passed=True,scope='Original donor debug-register programming helper with zero counts and null register arrays; returns without CP14 accesses',executed_rvas=seen),indent=2));print('Original zero-count debug programming returns without CP14')
