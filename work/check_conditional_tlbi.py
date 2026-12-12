import sys
sys.path.insert(0,'work/analysis-deps');from local_tlbi_adapter import install_sites
from elftools.elf.elffile import ELFFile
from unicorn import *
from unicorn.arm_const import *
with open('work/conditional_tlbi.o','rb') as f:b=ELFFile(f).get_section_by_name('.text').data()
for condition in [0,1]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,b);u.reg_write(UC_ARM_REG_R0,condition);u.reg_write(UC_ARM_REG_R3,0);u.reg_write(UC_ARM_REG_LR,0x10801);records=[];install_sites(u,0x10000,[dict(rva=4,original=b[4:8].hex(),opcode2=3,rt=3)],lambda uc,a,n:bytes(uc.mem_read(a,n)),records)
 try:u.emu_start(0x10001,0x10800,count=20);print(condition,'returned',hex(u.reg_read(UC_ARM_REG_PC)),records)
 except Exception as e:print(condition,type(e).__name__,str(e),hex(u.reg_read(UC_ARM_REG_CPSR)))
