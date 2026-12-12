import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from instruction_clock import InstructionClock
from armv7_mmu import build_identity,install_cpu
from qcom_mmcc_config import MmccConfig,BASE
for translated in [False,True]:
 for parent in [False,True]:
  clock=InstructionClock(1000000000);m=MmccConfig(clock.now);m.dsi_ahb_clocks['master'].parent_available=parent
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_write(0x10000,bytes.fromhex('016013682342fcd17047'));u.mem_write(0x10080,b'KEEP')
  u.mmio_map(BASE,4096,m.read,None,m.write,None);va=0x86c00000 if translated else BASE
  if translated:
   tables,_=build_identity([(0x10000,0x50000),(va,4096)],0x40000);u.mem_write(0x40000,tables)
   first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];pte=(first&~1023)+((va>>12)&255)*4;u.mem_write(pte,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
  u.hook_add(UC_HOOK_CODE,lambda *args:clock.advance_instructions(1))
  for reg,value in [(UC_ARM_REG_R0,va+8),(UC_ARM_REG_R1,0x40000200),(UC_ARM_REG_R2,va+0x1dc),(UC_ARM_REG_R4,1<<19),(UC_ARM_REG_LR,0x10101)]:u.reg_write(reg,value)
  u.emu_start(0x10001,0x10100,count=2000)
  assert bytes(u.mem_read(0x10080,4))==b'KEEP'
  if parent:
   assert u.reg_read(UC_ARM_REG_PC)==0x10100 and clock.now()>=1000 and m.dsi_ahb_clocks['master'].running
   assert m.access(0x1dc,4)==0xfff7ffff
   m.access(8,4,True,0x40000000);assert not m.dsi_ahb_clocks['master'].requested;clock.advance_instructions(1000);assert m.access(0x1dc,4)==0xffffffff
  else:assert u.reg_read(UC_ARM_REG_PC) in [0x10002,0x10004,0x10006] and not m.dsi_ahb_clocks['master'].running and m.access(0x1dc,4)==0xffffffff
  for offset,size,write,value in [(0x1dc,4,True,0),(8,4,True,0x100),(0x1dc,2,False,0),(0x1fc,4,False,0)]:
   try:m.access(offset,size,write,value);raise AssertionError('Accepted unsupported clock operation')
   except RuntimeError:pass
print('PASS: native timed DSI1 master AHB enable/poll and disable; direct/translated MMIO; absent parent never ready; SRAM preserved and unsupported operations rejected')
