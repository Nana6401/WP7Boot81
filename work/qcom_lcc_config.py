"""Declared disabled LCC configuration inputs; no audio clock/output backend.

NS/MD register locations from clock-8960.c. Read-only initial zero configuration
is synthetic. PLL0 has explicit disabled parameter latches; activation and
unknown accesses stop explicitly. No audio clock output or PLL lock is modeled.
"""
import json
from pathlib import Path
PLAN=Path(__file__).resolve().parent/'live-lcc-plan.json'
BASE=0x28000000
REGISTERS={0x48:'MI2S_NS',0x4c:'MI2S_MD',0x54:'PCM_NS',0x58:'PCM_MD',
 0x60:'CODEC_I2S_MIC_NS',0x64:'CODEC_I2S_MIC_MD',0x6c:'CODEC_I2S_SPKR_NS',0x70:'CODEC_I2S_SPKR_MD',
 0x78:'SPARE_I2S_MIC_NS',0x7c:'SPARE_I2S_MIC_MD',0x84:'SPARE_I2S_SPKR_NS',0x88:'SPARE_I2S_SPKR_MD',0xcc:'SLIMBUS_NS',0xd0:'SLIMBUS_MD'}
DISABLED_STATUS={0x50,0x5c,0x68,0x74,0x80,0x8c,0xd4}
SLIMBUS_DISABLED_MASKS={0xcc:0xff0001ff,0xd0:0xffff}
class LccConfig:
 def __init__(self):
  self.record=dict(scope=__doc__,registers={hex(k):v for k,v in REGISTERS.items()},reads=[],errors=[])
  from gcc_disabled_pll import DisabledPllBank
  self.pll_model=DisabledPllBank({'LCC_PLL0':(0,0x18)})
  self.record['disabled_pll']=self.pll_model.record
  self.slimbus_config={0xcc:0,0xd0:0};self.record['slimbus_disabled_configuration']=self.slimbus_config
 def read(self,u,offset,size,data):
  for i2s in getattr(self,'i2s_clocks',{}).values():
   if size==4 and i2s.owns(offset):return i2s.read(offset)
  backend=getattr(self,'slimbus_clock',None)
  if size==4 and backend is not None and backend.owns(offset):return backend.read(offset)
  if size==4 and self.pll_model.owns(offset):return self.pll_model.read(offset)
  if size==4 and offset in getattr(self,'slimbus_config',{}):return self.slimbus_config[offset]
  if size==4 and offset in DISABLED_STATUS:
   # These LCC branches use ENABLE-polarity status in clock-8960.c.
   # All supported NS/MD configuration remains zero; activation is rejected.
   self.record['reads'].append(dict(offset=hex(offset),value=0,scope='Declared inactive audio-clock enable-status input'))
   return 0
  if size!=4 or offset not in REGISTERS:
   self.record['errors'].append(dict(offset=hex(offset),size=size,write=False));raise RuntimeError('Unmodeled LCC read '+hex(offset))
  self.record['reads'].append(dict(offset=hex(offset),value=0));return 0
 def write(self,u,offset,size,value,data):
  for i2s in getattr(self,'i2s_clocks',{}).values():
   if size==4 and i2s.owns(offset):return i2s.write(offset,value)
  backend=getattr(self,'slimbus_clock',None)
  if size==4 and backend is not None and backend.owns(offset):return backend.write(offset,value)
  if size==4 and self.pll_model.owns(offset):return self.pll_model.write(offset,value)
  if size==4 and offset in getattr(self,'slimbus_config',{}):
   if value&~SLIMBUS_DISABLED_MASKS[offset]:raise RuntimeError('SLIMBUS active clock or unknown field requires a clock backend')
   self.slimbus_config[offset]=value;return value
  if size==4 and offset in REGISTERS and value==0:
   writes=self.record.setdefault('disabled_zero_writes',[]);writes.append(dict(offset=hex(offset),value=0))
   if len(writes)>128:del writes[:-128]
   return 0
  self.record['errors'].append(dict(offset=hex(offset),size=size,write=True,value=value));raise RuntimeError('LCC clock programming requires a clock backend at '+hex(offset))
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u']
 if p['expected_estimate']!=g['kernel_instruction_estimate'] or g.get('kernel_debug_events') or g.get('lcc_model'):raise ValueError('LCC checkpoint mismatch')
 from arm_fault_diagnostics import describe_mapping
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0
 if u.reg_read(UC_ARM_REG_PC)!=0x85c4d1d0 or u.reg_read(UC_ARM_REG_R0)!=0x83b6c054 or int(describe_mapping(u,0x83b6c054,False,4).get('physical_address','0'),16)!=BASE+0x54:raise ValueError('Not reviewed LCC configuration query')
 if any(a<BASE+4096 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('LCC backing overlaps')
 m=LccConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None);g['lcc_model']=m;g['out']['lcc_model']=m.record
 PLAN.rename(PLAN.with_suffix('.applied.json'))
