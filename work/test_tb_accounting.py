import sys
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('002001300328fcdb7047'));u.reg_write(UC_ARM_REG_LR,0x10801);seen=[]
def block(uc,address,size,data):seen.append((hex(address),size,uc.ctl_request_cache(address)))
u.hook_add(UC_HOOK_BLOCK,block);u.emu_start(0x10001,0x10800,count=100);print(seen)
