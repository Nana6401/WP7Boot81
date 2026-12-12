"""Bounded QUP I2C configuration and idle status; no bus transfers or replies."""
import json,importlib
from pathlib import Path
PLAN=Path(__file__).with_name('live-qup-config-5000m.json')
class I2cConfig:
 OFFSETS={0,8,0x10,0x18,0x1c,0x20,0x28,0x100,0x150,0x200,0x208,0x400,0x404}
 def __init__(self,parent):
  self.parent=parent;self.registers={off:0 for off in self.OFFSETS};self.registers[8]=0xa5
  self.record=dict(scope=__doc__,fifo_geometry='Explicit virtual low10=0xa5, writable FIFO/block modes only; BAM unsupported',writes=0)
 def read(self,off):return self.registers[off]
 def write(self,off,value):
  m=self.parent
  if type(value) is not int or not 0<=value<1<<32:raise RuntimeError('Invalid QUP configuration word')
  if off in (0x18,0x1c,0x404):
   mask={0x18:0xff0,0x1c:0x7c,0x404:0xfffffc}[off]
   if value&~mask:raise RuntimeError('Unsupported QUP status-clear bit')
   self.registers[off]&=~value
  else:
   m.settle()
   if not m.initialized or m.state not in (0,3) or m.pending and m.target!=0:raise RuntimeError('QUP configuration requires initialized reset/pause state')
   if off==0:
    if value&~0x22df or value&0xf00!=0x200 or value&31 not in (7,15):raise RuntimeError('Unsupported QUP I2C configuration')
   elif off==0x10:
    if value:raise RuntimeError('QUP test/loopback mode unsupported')
   elif off==8:
    if value&~0xffff or (value>>10)&3 not in (0,1) or (value>>12)&3 not in (0,1):raise RuntimeError('Unsupported QUP FIFO/BAM mode')
    value=(value&0xfc00)|0xa5
   elif off in (0x100,0x150,0x200,0x208,0x400):
    if value>0xffff:raise RuntimeError('QUP configuration count/divider exceeds bound')
   elif off==0x20:
    if value&~0x7c:raise RuntimeError('Unknown QUP error enable')
   elif off==0x28:
    if value&~0x3ff0:raise RuntimeError('Unknown QUP operational mask')
   else:raise RuntimeError('Unsupported QUP configuration offset')
   self.registers[off]=value
  self.record['writes']+=1
 def state_flags(self):return 0x10 if self.registers[0]&0xf00==0x200 else 0
 def reset(self):
  for off in self.registers:self.registers[off]=0xa5 if off==8 else 0

def apply_plan(g):
 if not PLAN.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2,UC_ARM_REG_R3
 from arm_fault_diagnostics import describe_mapping
 from checkpoint_codec import architectural_state
 u=g['u']
 if json.loads(PLAN.read_text())!={'count':4877326290} or g['kernel_instruction_estimate']!=4877326290 or u.reg_read(UC_ARM_REG_PC)!=0x90cfd986 or u.reg_read(UC_ARM_REG_R3)!=0x20f or g.get('kernel_debug_events'):raise ValueError('QUP I2C config boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R2),True,4).get('physical_address')!='0x16280000':raise ValueError('QUP3 configuration mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 source=importlib.reload(__import__('qcom_qup_controller'))
 for m in g['qup_controllers'].values():
  if getattr(m,'config_backend',None):raise ValueError('QUP configuration already attached')
  m.config_backend=I2cConfig(m);m.record['configuration']=m.config_backend.record
  type(m).read.__code__=source.QupController.read.__code__;type(m).write.__code__=source.QupController.write.__code__
 assert before==(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 PLAN.rename(PLAN.with_suffix('.applied.json'))


def apply_clock_gated_configuration(g):
 path=PLAN.with_name('live-qup-gated-config-5000m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC
 if json.loads(path.read_text())!={'count':4877326308} or g['kernel_instruction_estimate']!=4877326308 or g['u'].reg_read(UC_ARM_REG_PC)!=0x90cfd986 or g.get('kernel_debug_events'):raise ValueError('QUP gated-config boundary mismatch')
 for m in g['qup_controllers'].values():type(m.config_backend).write.__code__=I2cConfig.write.__code__
 path.rename(path.with_suffix('.applied.json'))


def apply_test_disabled(g):
 path=PLAN.with_name('live-qup-test-disabled-5000m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2
 if json.loads(path.read_text())!={'count':4877326326} or g['kernel_instruction_estimate']!=4877326326 or g['u'].reg_read(UC_ARM_REG_PC)!=0x90cfd9a6 or g['u'].reg_read(UC_ARM_REG_R2)!=0 or g.get('kernel_debug_events'):raise ValueError('QUP test-disable boundary mismatch')
 for m in g['qup_controllers'].values():
  b=m.config_backend;type(b).OFFSETS=set(I2cConfig.OFFSETS);b.registers[0x10]=0;type(b).write.__code__=I2cConfig.write.__code__
 path.rename(path.with_suffix('.applied.json'))
