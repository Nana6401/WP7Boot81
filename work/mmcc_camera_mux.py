"""CSI PIX/RDI clock selection/gates; no ready register or camera data path."""
class CameraMux:
 # gate register/bit, first source register/bit, second source register/bit
 PROFILES={'pix':(0x58,26,0x58,25,0x238,13),'pix1':(0x238,10,0x238,8,0x238,9),'rdi':(0x58,13,0x58,12,0x238,12),'rdi1':(0x238,2,0x238,0,0x238,1),'rdi2':(0x238,6,0x238,4,0x238,5)}
 def __init__(self,registers,parents,clock):
  self.registers=registers;self.parents=parents;self.clock=clock;self.signatures={};self.deadlines={};self.record=dict(scope=__doc__,outputs={});self.request()
 def request(self):
  for name,(reg,bit,sreg,sbit,treg,tbit) in self.PROFILES.items():
   source=2 if self.registers[treg]&(1<<tbit) else int(bool(self.registers[sreg]&(1<<sbit)))
   sig=(bool(self.registers[reg]&(1<<bit)),source)
   if self.signatures.get(name)!=sig:self.signatures[name]=sig;self.deadlines[name]=self.clock()+1000
  self.settle()
 def settle(self):
  for name,(requested,source) in self.signatures.items():
   parent=self.parents[source];parent.settle()
   running=bool(requested and parent.record['core_running'] and self.clock()>=self.deadlines[name])
   self.record['outputs'][name]=dict(requested=requested,parent=source,running=running)

def apply_plan(g):
 import json,importlib
 from pathlib import Path
 path=Path(__file__).with_name('live-camera-mux-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R1
 if json.loads(path.read_text())!={'count':4367529138} or g['kernel_instruction_estimate']!=4367529138 or g['u'].reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or g['u'].reg_read(UC_ARM_REG_R1)!=0x4000040 or g.get('kernel_debug_events'):raise ValueError('Camera mux boundary mismatch')
 m=g['mmcc_model'];m.camera_mux=CameraMux(m.registers,m.csi_clocks,g['instruction_clock'].now);m.record['camera_mux']=m.camera_mux.record
 source=importlib.reload(__import__('qcom_mmcc_config'));held=type(m).access.__globals__
 for off in (0x58,0x238,0x210,0x214):held['MASKS'][off]=held['MASKS'].get(off,0)|source.MASKS[off]
 type(m).access.__code__=source.MmccConfig.access.__code__
 importlib.reload(__import__('mmcc_reset_lines'))
 path.rename(path.with_suffix('.applied.json'))
