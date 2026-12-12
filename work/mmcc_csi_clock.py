"""CSI0/1/2 root/core/PHY clock gates per clock-8960.c; no camera engine."""
from mmcc_gfx3d_clock import Gfx3dClock
class CsiClock(Gfx3dClock):
 control_mask=0x1e5;branch_mask=0x101
 PROFILES={0:(0x40,0x44,0x48,13,9),1:(0x24,0x28,0x10,14,10),2:(0x22c,0x230,0x234,29,29)}
 def __init__(self,index,registers,clock,pll,pll8):
  super().__init__(registers,clock,pll,pll8);self.cc,self.md,self.ns,self.halt,self.phy_halt=self.PROFILES[index]
  for off in (self.cc,self.md,self.ns):registers.setdefault(off,0)
  self.record['scope']=__doc__;self.record['index']=index
 def owns(self,off):return off in (self.cc,self.md,self.ns)
 def decode(self,cc):
  ns=self.registers[self.ns];md=self.registers[self.md];source=ns&7;hz=self.source_hz(source);m=n=1;div=((ns>>14)&3)+1
  if ns&0x80:return (0,source,1,1,0)
  if cc&0x20:
   m=(md>>8)&255;n=m+(~(ns>>24)&255)
   if (cc>>6)&3!=2 or not 0<m<n<=255 or (~md)&255!=n:raise RuntimeError('Invalid CSI M/N encoding')
  return (0,source,m,div*n,hz)
 def read(self,off):self.settle();return self.registers[off]
 def write(self,off,value):
  masks={self.cc:self.control_mask,self.md:0xffff,self.ns:0xff00c087}
  if off not in masks or type(value) is not int or value<0 or value&~masks[off]:raise RuntimeError('Unsupported CSI clock field')
  old=self.registers[self.cc]
  held_reset=bool(self.registers[self.ns]&0x80)
  asserting_reset=off==self.ns and bool(value&0x80)
  if old&4 and old&0x20 and old&self.branch_mask and not held_reset and not asserting_reset and (off!=self.cc and value!=self.registers[off] or off==self.cc and value&4 and (old^value)&0xc0):raise RuntimeError('CSI source programming while active')
  if off==self.ns:self.source_hz(value&7)
  if off==self.cc and value&4:self.decode(value)
  self.registers[off]=value;self.deadline=self.clock()+1000
 def settle(self):
  cc=self.registers[self.cc];sig=self.decode(cc) if cc&4 else None
  self.running=bool(sig and sig[4] and self.clock()>=self.deadline)
  self.record.update(root_running=self.running,core_running=bool(self.running and cc&1),phy_running=bool(self.running and cc&0x100))
  if sig:self.record.update(nominal_hz=sig[4]*sig[2]//sig[3])
 def status(self,off):
  self.settle();bit=self.halt if off==0x1cc else self.phy_halt;on=self.record['core_running'] if off==0x1cc else self.record['phy_running']
  return 0xffffffff^((1<<bit) if on else 0)

def apply_plan(g):
 import json,importlib
 from pathlib import Path
 path=Path(__file__).with_name('live-csi-clock-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
 from checkpoint_codec import architectural_state
 u=g['u'];m=g['mmcc_model']
 if json.loads(path.read_text())!={'count':4367453231} or g['kernel_instruction_estimate']!=4367453231 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=4 or g.get('kernel_debug_events') or getattr(m,'csi_clocks',None):raise ValueError('CSI clock boundary mismatch')
 if m.registers[0x40]!=0:raise ValueError('Unexpected prior CSI control')
 before=(architectural_state(u),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 m.csi_clocks={i:CsiClock(i,m.registers,g['instruction_clock'].now,m.pll_model,m.vfe_clock.pll8) for i in range(3)}
 m.record['csi_clocks']={i:c.record for i,c in m.csi_clocks.items()}
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 assert before==(architectural_state(u),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 path.rename(path.with_suffix('.applied.json'))


def apply_update(g):
 import json
 from pathlib import Path
 path=Path(__file__).with_name('live-csi-reset-update-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
 if json.loads(path.read_text())!={'count':4367459768} or g['kernel_instruction_estimate']!=4367459768 or g['u'].reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or g['u'].reg_read(UC_ARM_REG_R1)!=0xf8000081 or g.get('kernel_debug_events'):raise ValueError('CSI reset-programming boundary mismatch')
 for m in g['mmcc_model'].csi_clocks.values():type(m).write.__code__=CsiClock.write.__code__
 path.rename(path.with_suffix('.applied.json'))


def apply_mnd_enable(g):
 import json
 from pathlib import Path
 path=Path(__file__).with_name('live-csi-mnd-enable-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
 if json.loads(path.read_text())!={'count':4367459801} or g['kernel_instruction_estimate']!=4367459801 or g['u'].reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or g['u'].reg_read(UC_ARM_REG_R1)!=0xa5 or g.get('kernel_debug_events'):raise ValueError('CSI MND enable boundary mismatch')
 for m in g['mmcc_model'].csi_clocks.values():type(m).write.__code__=CsiClock.write.__code__
 path.rename(path.with_suffix('.applied.json'))


class CsiTimerClock(CsiClock):
 control_mask=0xae5;branch_mask=0xa01
 PROFILES={3:(0x160,0x164,0x168,0,0)}
 def status(self,off):
  self.settle();result=0xffffffff
  if off==0x1e8 and self.running:
   for enable,halt in [(0,17),(9,18),(11,30)]:
    if self.registers[self.cc]&(1<<enable):result&=~(1<<halt)
  return result

def apply_timer(g):
 import json
 from pathlib import Path
 path=Path(__file__).with_name('live-csi-timer-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
 if json.loads(path.read_text())!={'count':4367465345} or g['kernel_instruction_estimate']!=4367465345 or g['u'].reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or g['u'].reg_read(UC_ARM_REG_R1)!=4 or g.get('kernel_debug_events'):raise ValueError('CSI timer boundary mismatch')
 m=g['mmcc_model']
 for old in m.csi_clocks.values():
  type(old).write.__code__=CsiClock.write.__code__
  type(old).control_mask=0x1e5;type(old).branch_mask=0x101
 timer=CsiTimerClock(3,m.registers,g['instruction_clock'].now,m.pll_model,m.vfe_clock.pll8)
 m.csi_clocks[3]=timer;m.record['csi_clocks'][3]=timer.record
 path.rename(path.with_suffix('.applied.json'))


def apply_bypass_programming(g):
 import json
 from pathlib import Path
 path=Path(__file__).with_name('live-csi-bypass-update-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
 if json.loads(path.read_text())!={'count':4367492606} or g['kernel_instruction_estimate']!=4367492606 or g['u'].reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or g['u'].reg_read(UC_ARM_REG_R1)!=1 or g.get('kernel_debug_events'):raise ValueError('CSI bypass boundary mismatch')
 for m in g['mmcc_model'].csi_clocks.values():type(m).write.__code__=CsiClock.write.__code__
 path.rename(path.with_suffix('.applied.json'))


class CameraClock(CsiClock):
 control_mask=0x1e5;branch_mask=1
 def decode(self,cc):
  sig=CsiClock.decode(self,cc)
  return (*sig[:4],0) if cc&0x100 else sig
 PROFILES={4:(0x140,0x144,0x148,0,15),5:(0x154,0x158,0x15c,0,16),6:(0x220,0x224,0x228,0,31)}
 def status(self,off):
  self.settle()
  return 0xffffffff^((1<<self.phy_halt) if off==0x1e8 and self.running and self.registers[self.cc]&1 else 0)

def apply_camera(g):
 import json
 from pathlib import Path
 path=Path(__file__).with_name('live-camera-clock-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
 if json.loads(path.read_text())!={'count':4367505158} or g['kernel_instruction_estimate']!=4367505158 or g['u'].reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or g['u'].reg_read(UC_ARM_REG_R1)!=4 or g.get('kernel_debug_events'):raise ValueError('Camera clock boundary mismatch')
 m=g['mmcc_model']
 for index in (4,5,6):
  c=CameraClock(index,m.registers,g['instruction_clock'].now,m.pll_model,m.vfe_clock.pll8)
  m.csi_clocks[index]=c;m.record['csi_clocks'][index]=c.record
 path.rename(path.with_suffix('.applied.json'))


def apply_camera_update_pulse(g):
 import json
 from pathlib import Path
 path=Path(__file__).with_name('live-camera-update-pulse-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
 if json.loads(path.read_text())!={'count':4367511768} or g['kernel_instruction_estimate']!=4367511768 or g['u'].reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or g['u'].reg_read(UC_ARM_REG_R1)!=0x185 or g.get('kernel_debug_events'):raise ValueError('Camera update-pulse mismatch')
 for index in (4,5,6):
  old=type(g['mmcc_model'].csi_clocks[index]);old.control_mask=0x1e5;old.decode=CameraClock.decode
  g['mmcc_model'].csi_clocks[index].record['donor_update_pulse']='CC bit8 set then cleared at QCpep RVA2572e..25740. Physical identity unconfirmed; virtual clock held unavailable during pulse, no engine effect.'
 path.rename(path.with_suffix('.applied.json'))


from mmcc_rot_ahb_clock import RotAhbClock
class CsiAhbClock(RotAhbClock):
 enable_mask=1<<7;halt_mask=1<<16

def apply_ahb(g):
 import json,importlib
 from pathlib import Path
 path=Path(__file__).with_name('live-csi-ahb-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
 if json.loads(path.read_text())!={'count':4367515842} or g['kernel_instruction_estimate']!=4367515842 or g['u'].reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or g['u'].reg_read(UC_ARM_REG_R1)!=0x74053ea8 or g.get('kernel_debug_events'):raise ValueError('CSI AHB boundary mismatch')
 m=g['mmcc_model'];m.aux_ahb_clocks['csi']=CsiAhbClock(g['instruction_clock'].now)
 m.record['aux_ahb_clocks']['csi']=m.aux_ahb_clocks['csi'].record
 m.registers.setdefault(0x214,0)
 importlib.reload(__import__('mmcc_reset_lines'))
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 path.rename(path.with_suffix('.applied.json'))


def apply_misc_zero(g):
 import json,importlib
 from pathlib import Path
 path=Path(__file__).with_name('live-camera-misc-zero-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
 if json.loads(path.read_text())!={'count':4367522772} or g['kernel_instruction_estimate']!=4367522772 or g['u'].reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or g['u'].reg_read(UC_ARM_REG_R1)!=0 or g.get('kernel_debug_events'):raise ValueError('MISC_CC3 disabled boundary mismatch')
 m=g['mmcc_model'];m.registers.setdefault(0x238,0)
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 path.rename(path.with_suffix('.applied.json'))


def apply_misc_write(g):
 import json,importlib
 from pathlib import Path
 path=Path(__file__).with_name('live-camera-misc-write-4500m.json')
 if not path.exists():return
 if json.loads(path.read_text())!={'count':4367522774} or g['kernel_instruction_estimate']!=4367522774 or g.get('kernel_debug_events'):raise ValueError('MISC disabled-write boundary mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));type(g['mmcc_model']).access.__code__=source.MmccConfig.access.__code__
 path.rename(path.with_suffix('.applied.json'))


def apply_namespace_masks(g):
 import json
 from pathlib import Path
 path=Path(__file__).with_name('live-camera-namespace-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
 if json.loads(path.read_text())!={'count':4367522776} or g['kernel_instruction_estimate']!=4367522776 or g['u'].reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or g['u'].reg_read(UC_ARM_REG_R1)!=0 or g.get('kernel_debug_events'):raise ValueError('Retained MMCC mask boundary mismatch')
 import qcom_mmcc_config
 m=g['mmcc_model'];held=type(m).access.__globals__
 for off in (0x20c,0x210,0x214,0x238):held['MASKS'][off]=held['MASKS'].get(off,0)|qcom_mmcc_config.MASKS[off]
 held['READ_ONLY_CONFIG'].pop(0x238,None)
 path.rename(path.with_suffix('.applied.json'))
