import sys,struct,pickle
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_usb_config import UsbConfig,BASE
for translated in (False,True):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);m=UsbConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None);va=0x89b0e000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(va,4096)],0x40000);u.mem_write(0x40000,tables);first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];pte=(first&~1023)+((va>>12)&255)*4;u.mem_write(pte,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
 u.mem_write(0x10000,bytes.fromhex('1a601a687047'));u.reg_write(UC_ARM_REG_R3,va+0x184);u.reg_write(UC_ARM_REG_LR,0x10801)
 for value in (0x80000000,0):
  u.reg_write(UC_ARM_REG_R2,value);u.emu_start(0x10001,0x10800,count=3);assert u.reg_read(UC_ARM_REG_R2)==value and m.portsc==value
 assert pickle.loads(pickle.dumps(m)).portsc==m.portsc
 for value in (1,3,0):
  m.access(0x240,4,True,value);assert m.access(0x240,4)==value
 for off,size,value in ((0x144,4,0),(0x140,4,1),(0x184,1,0),(0x184,4,1),(0x240,4,4)):
  try:m.access(off,size,True,value)
  except RuntimeError:pass
  else:raise AssertionError('Unknown USB register, width or connection field accepted')
print('PASS: native direct/translated PORTSC configuration/readback, state persistence and active/unknown-field guards')
from instruction_clock import InstructionClock
class Clock:
 ready=True
 def halt_bits_clear(self):return int(self.ready)
c=InstructionClock();parent=Clock();m=UsbConfig(c.now,parent)
m.access(0x140,4,True,2);c.advance_wait(9999);assert m.access(0x140,4)==2
c.advance_wait(1);assert m.access(0x140,4)==0 and m.record['core_reset_completions']==1
parent.ready=False;m.access(0x140,4,True,2);c.advance_wait(20000);assert m.access(0x140,4)==2
parent.ready=True;assert m.access(0x140,4)==0
print('PASS: timed USB core reset, no early self-clear, source-clock loss holds reset, no run/transfer completion')
