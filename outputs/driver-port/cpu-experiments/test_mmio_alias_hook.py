import sys,struct
sys.path.insert(0,'work/analysis-deps');sys.path.insert(0,'work')
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x100000,0x2000);u.mem_map(0x4000000,0x10000);tables,_=build_identity([(0x100000,0x2000),(0x200000,0x1000),(0x4000000,0x10000)],0x4000000);t=bytearray(tables);l1=struct.unpack_from('<I',t,2*4)[0]&~0x3ff;struct.pack_into('<I',t,l1-0x4000000,0x101000|0x47e);u.mem_write(0x4000000,bytes(t));u.mem_write(0x100000,bytes.fromhex('08687047'));u.mem_write(0x101000,struct.pack('<I',123));install_cpu(u,0x4000000);u.reg_write(UC_ARM_REG_R1,0x200000);u.reg_write(UC_ARM_REG_LR,0x100801);seen=[]
u.hook_add(UC_HOOK_MEM_READ,lambda uc,a,address,size,value,data:seen.append(hex(address)));u.emu_start(0x100001,0x100800,count=10);print('read',u.reg_read(UC_ARM_REG_R0),'hook addresses',seen)
