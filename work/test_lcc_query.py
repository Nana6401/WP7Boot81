import sys,struct
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from qcom_lcc_config import LccConfig,BASE
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/DRIVERS/QCpep8930.sys')
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image());u.mem_map(0x10000,0x30000)
m=LccConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None);u.mem_write(0x4ced30,struct.pack('<I',BASE));u.reg_write(UC_ARM_REG_SP,0x30000);u.reg_write(UC_ARM_REG_LR,0x10001);u.reg_write(UC_ARM_REG_R1,0x18000)
u.emu_start(0x428291,0x10000,count=10000)
assert u.reg_read(UC_ARM_REG_PC)==0x10000 and int.from_bytes(u.mem_read(0x18000,4),'little')==2
assert m.read(u,0x18,4,None)==0
for off in [0x50,0x5c,0x68,0xd4]:assert m.read(u,off,4,None)==0
for off in [0x1c,0x24,0x100]:
 try:m.read(u,off,4,None)
 except RuntimeError:pass
 else:raise AssertionError('Unknown/status register returned success')
try:m.write(u,0x54,4,1,None)
except RuntimeError:pass
else:raise AssertionError('Programming silently accepted')
for off,value in [(0,7),(0x18,0),(0x10,1)]:
 try:m.write(u,off,4,value,None)
 except RuntimeError:pass
 else:raise AssertionError('Unsupported LCC PLL activation/status write accepted')
assert m.read(u,0x18,4,None)==0
print('PASS: native donor PCM query; disabled PLL0 inputs; activation/status/unknown writes rejected')

m.write(u,0x14,4,0xc00000,None)
assert m.read(u,0x18,4,None)==0
print('PASS: PLL0 MN/main-output configuration while disabled produces no lock')

m.write(u,0,4,0x104800,None)
assert m.read(u,0x18,4,None)==0
print('PASS: unvoted FSM arming leaves PLL0 unlocked')
