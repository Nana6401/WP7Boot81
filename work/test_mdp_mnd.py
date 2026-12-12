import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig,BASE
from mmcc_pll2 import Pll2,PARAMS
from unicorn import *
from unicorn.arm_const import *
import pefile
c=InstructionClock();m=MmccConfig(c.now);bank=m.pll_model;bank.values.update(PARAMS);pll=Pll2(bank,c.now);bank.pll2_backend=pll
pll.access(0x31c,True,4)
try:pll.access(0x31c,True,6);raise AssertionError('Bypass released before5us')
except RuntimeError:pass
c.advance_wait(5000);pll.access(0x31c,True,6);c.advance_wait(59999);assert pll.access(0x334)==0
try:pll.access(0x31c,True,7);raise AssertionError('Enabled unlocked PLL output')
except RuntimeError:pass
c.advance_wait(1);pll.access(0x31c,True,7);assert pll.hz()==800000000
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys');u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image());u.mem_map(0x10000,0x30000);u.mem_write(0x4ced34,struct.pack('<I',BASE));u.mem_write(0x12000,struct.pack('<5I',12,1,2,9,9));u.mmio_map(BASE,4096,m.read,None,m.write,None)
for obj in (0x4b3b18,0x4b3b64):
 desc=struct.unpack('<I',u.mem_read(obj+8,4))[0]
 for at in (0,8,16,24,32):
  off=struct.unpack('<I',u.mem_read(desc+at,4))[0]
  if off:u.mem_write(desc+at,struct.pack('<I',BASE+off))
for desired in (1,0):
 u.reg_write(UC_ARM_REG_R1,0x12000);u.reg_write(UC_ARM_REG_SP,0x30000);u.reg_write(UC_ARM_REG_LR,0x10001);u.emu_start(0x422001,0x10000,count=3000)
 assert u.reg_read(UC_ARM_REG_PC)==0x10000 and (m.registers[0xc0]>>11)&1==desired
 cc=m.registers[0xc0]|5|(1<<(5 if desired else 8));m.access(0xc0,4,True,cc);assert m.access(0x1d0,4)&(1<<10)
 c.advance_instructions(1000);assert m.access(0x1d0,4)==0xfffffbff
 assert m.mdp_clock.record['rate_numerator']==1600000000 and m.mdp_clock.record['rate_denominator']==9
 before=dict(m.registers)
 try:m.access(0xd0,4,True,m.registers[0xd0]^(1<<(0 if desired else 3)));raise AssertionError('Active source changed')
 except RuntimeError:pass
 assert before==m.registers
pll.parent_available=False;assert m.access(0x1d0,4)==0xffffffff
pll.parent_available=True;assert m.access(0x1d0,4)==0xffffffff;c.advance_wait(60000);assert m.access(0x1d0,4)==0xfffffbff
pll.access(0x31c,True,0);assert m.access(0x1d0,4)==0xffffffff
bank.values[0x328]=0;pll.access(0x31c,True,4);c.advance_wait(5000);pll.access(0x31c,True,6);c.advance_wait(60000);assert pll.access(0x334)==0
print('PASS: native full MDP programmer across both M/N banks, rational800MHz*2/9, timed gate and PLL boundaries, unavailable/invalid source and active-bank rejection')
