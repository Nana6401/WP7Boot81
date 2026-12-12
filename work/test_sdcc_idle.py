import sys
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from qcom_sdcc_idle import SdccIdle,BASE
t=[0];m=SdccIdle(lambda:t[0]);u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('016002687047'));u.mmio_map(BASE,4096,m.read,None,m.write,None)
assert m.read(u,12,4,None)==0 and m.read(u,0x34,4,None)==0xc0000
u.reg_write(UC_ARM_REG_R0,BASE+4);u.reg_write(UC_ARM_REG_R1,0x9300);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=3)
assert u.reg_read(UC_ARM_REG_R2)==0x9300 and m.read(u,0x6c,4,None)==1
t[0]=199;assert m.read(u,0x6c,4,None)==1
t[0]=200;assert m.read(u,0x6c,4,None)==0
for off,value in ((12,0x401),(0x2c,1),(0x3c,0x40000),(0x34,0),(0x40,1),(0x38,0x80000000)):
 before=(dict(m.regs),m.busy_until)
 try:m.write(u,off,4,value,None)
 except RuntimeError:pass
 else:raise AssertionError((off,value))
 assert before==(dict(m.regs),m.busy_until)
try:m.read(u,0x50,4,None)
except RuntimeError:pass
else:raise AssertionError('unverified version read accepted')
m.write(u,0x3c,4,0x8003ff,None);assert m.read(u,0x3c,4,None)==0x8003ff and not m.read(u,0x34,4,None)&0x8003ff
m.write(u,0x38,4,0x7ffffff,None);assert m.read(u,0x34,4,None)==0xc0000
print('PASS: native SDCC configuration/readback, write latency, idle status, no fake command/data/IRQ completion, strict fields')
