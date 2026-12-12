"""Virtual MSM RNG FIFO supplied by host OS entropy, not phone noise hardware."""
import os,json,importlib
from pathlib import Path
BASE=0x1a500000
class Prng:
 def __init__(self,clock,votes):
  self.clock=clock;self.votes=votes;self.config=2;self.lfsr=0xdddd;self.fifo=b'';self.deadline=clock()+1000
  self.record=dict(scope='Explicit firmware-enabled virtual RNG profile. Host OS entropy, 16-word FIFO, 1us refill, modeled SC0/PLL8 clock gating; no claim of Lumia noise hardware.',words=0,refills=0)
 def available(self):return not bool(self.votes.read(0x2fd8)&(1<<10))
 def settle(self):
  if self.available() and self.config&2 and not self.fifo and self.clock()>=self.deadline:
   if self.record['words']>=65536:raise RuntimeError('Bounded RNG entropy allowance reached')
   self.fifo=os.urandom(64);self.record['refills']+=1
 def read(self,u,off,size,data):
  if size!=4:raise RuntimeError('Unsupported RNG width')
  if off in (0x100,0x104):return self.lfsr if off==0x100 else self.config
  if off not in (0,4):raise RuntimeError('Unmodeled RNG register')
  self.settle();ready=self.available() and bool(self.config&2) and bool(self.fifo)
  if off==4:return int(ready)
  if not ready:raise RuntimeError('RNG data read without available entropy')
  value=int.from_bytes(self.fifo[:4],'little');self.fifo=self.fifo[4:];self.record['words']+=1
  if not self.fifo:self.deadline=self.clock()+1000
  return value
 def write(self,u,off,size,value,data):
  if size!=4 or not self.available():raise RuntimeError('RNG configuration requires clock and 32-bit access')
  if off==0x104 and value in (0,2):
   self.config=value;self.fifo=b'';self.deadline=self.clock()+1000
  elif off==0x100 and value==0xdddd:self.lfsr=value
  else:raise RuntimeError('Unsupported RNG configuration')

def apply_plan(g):
 path=Path(__file__).with_name('live-prng-4500m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R3
 from arm_fault_diagnostics import describe_mapping
 from checkpoint_codec import architectural_state,device_fingerprints
 u=g['u']
 if json.loads(path.read_text())!={'count':4355771090} or g['kernel_instruction_estimate']!=4355771090 or u.reg_read(UC_ARM_REG_PC)!=0x8a2ee268 or g.get('kernel_debug_events') or g.get('prng_model'):raise ValueError('RNG boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R3)+4,False,4).get('physical_address')!='0x1a500004':raise ValueError('RNG mapping mismatch')
 if any(a<BASE+4096 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('RNG overlap')
 before=(architectural_state(u),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 m=Prng(g['instruction_clock'].now,g['gcc_config_model'].sc0_votes)
 u.mmio_map(BASE,4096,m.read,None,m.write,None);g['prng_model']=m;g['out']['prng_model']=m.record
 import checkpoint_codec
 device_fingerprints.__code__=importlib.reload(checkpoint_codec).device_fingerprints.__code__
 assert before==(architectural_state(u),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 path.rename(path.with_suffix('.applied.json'))
