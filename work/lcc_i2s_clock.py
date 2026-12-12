"""Virtual LCC I2S M/N roots and OSR/bit gates; no codec, audio or DMA."""
import json,importlib
from pathlib import Path
PLAN=Path(__file__).with_name('live-lcc-i2s-5000m.json')
class I2sClock:
 PROFILES={0x48:(0x4c,0x50,False),0x60:(0x64,0x68,True),0x6c:(0x70,0x74,True),0x78:(0x7c,0x80,True),0x84:(0x88,0x8c,True)}
 def __init__(self,ns,clock,audio):
  self.ns=ns;self.md,self.status_offset,self.divided=self.PROFILES[ns];self.clock=clock;self.audio=audio;self.registers={ns:0,self.md:0};self.deadline=clock()
  self.osr_bit=21 if self.divided else 17;self.reset_bit=23 if self.divided else 19;self.bit_bit=19 if self.divided else 15;self.external_bit=18 if self.divided else 14
  self.record=dict(scope=__doc__,ns=hex(ns),virtual_gate_ns=1000,external_clock_present=False,osr_running=False,bit_running=False)
 def owns(self,off):return off in (self.ns,self.md,self.status_offset)
 def rate(self,ns):
  source=ns&7
  if source not in (0,2,6):raise RuntimeError('Unsupported I2S clock source')
  hz=27000000 if source==0 else self.audio.hz() if source==2 else 0
  if ns&0x80:return 0
  m=n=1
  if ns&0x100:
   md=self.registers[self.md];m=(md>>8)&255;n=m+(~(ns>>24)&255)
   if ns&0x60!=0x40 or not 0<m<=n<=255 or (~md)&255!=n:raise RuntimeError('Invalid I2S M/N configuration')
  return hz*m//((((ns>>3)&3)+1)*n)
 def settle(self):
  ns=self.registers[self.ns];hz=self.rate(ns) if ns&0x200 else 0;ready=bool(hz and self.clock()>=self.deadline)
  osr=bool(ready and ns&(1<<self.osr_bit) and not ns&(1<<self.reset_bit))
  bit=bool(ready and ns&(1<<self.bit_bit) and not ns&(1<<self.external_bit))
  divisor=((ns>>10)&(255 if self.divided else 15))+1
  self.record.update(nominal_root_hz=hz,osr_running=osr,bit_running=bit,nominal_bit_hz=hz//divisor if bit else 0)
  return int(osr)<<1 # Reference OSR ENABLE status bit1; no invented codec-ready bits.
 def read(self,off):return self.settle() if off==self.status_offset else self.registers[off]
 def write(self,off,value):
  if off not in self.registers or type(value) is not int or not 0<=value<1<<32:raise RuntimeError('Invalid I2S register/status write')
  old=self.registers[self.ns];active=bool(old&((1<<self.osr_bit)|(1<<self.bit_bit)) and old&0x200)
  reset=bool(old&0x80 or off==self.ns and value&0x80)
  if off==self.md:
   if value&~0xffff or active and old&0x100 and not reset:raise RuntimeError('I2S active or unsupported MD programming')
  else:
   mask=0xffafffff if self.divided else 0xff0affff
   if value&~mask:raise RuntimeError('Unknown I2S NS field')
   if active and old&0x100 and not reset and value&0x200 and value&((1<<self.osr_bit)|(1<<self.bit_bit)) and (old^value)&0xff00017f:raise RuntimeError('I2S active source/MND programming')
   self.rate(value)
  self.registers[off]=value;self.deadline=self.clock()+1000

def apply_plan(g):
 if not PLAN.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
 from arm_fault_diagnostics import describe_mapping
 from checkpoint_codec import architectural_state,device_fingerprints
 u=g['u'];m=g['lcc_model']
 if json.loads(PLAN.read_text())!={'count':4948872871} or g['kernel_instruction_estimate']!=4948872871 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x200 or g.get('kernel_debug_events') or getattr(m,'i2s_clocks',None):raise ValueError('LCC I2S boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x2800006c':raise ValueError('LCC I2S mapping mismatch')
 before=(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 m.i2s_clocks={ns:I2sClock(ns,g['instruction_clock'].now,m.slimbus_clock.audio) for ns in I2sClock.PROFILES};m.record['i2s_clocks']={hex(ns):c.record for ns,c in m.i2s_clocks.items()}
 source=importlib.reload(__import__('qcom_lcc_config'));type(m).read.__code__=source.LccConfig.read.__code__;type(m).write.__code__=source.LccConfig.write.__code__
 assert before[0]==architectural_state(u) and before[2:]==(g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 PLAN.rename(PLAN.with_suffix('.applied.json'))
