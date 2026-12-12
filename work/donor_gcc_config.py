"""Finite donor configuration latches through verified GCC accessor aliases.

Offset 0x2190 has unconfirmed physical semantics. SDC1..5 HCLK offsets and
HWCG bit6 follow clock-8960.c. Zero initial state is an explicit virtual
scenario, not a Lumia measurement or clock-ready response.
"""
import json,importlib,hashlib
from gcc_clock_queries import REGISTERS as READ_ONLY_CONFIG
from pathlib import Path
PLAN=Path(__file__).resolve().parent/'live-gcc-config-plan.json'
MASKS={0x33e0:0x10,0x2190:15,**{0x2820+0x20*i:0x40 for i in range(5)}}
MASKS.update({0x2830+0x20*i:1 for i in range(5)})
from gcc_hwcg_config import REGISTERS as HWCG_CONFIG
MASKS.update({off:0x40 for off in HWCG_CONFIG})
# HFPLL configuration bit22, traced donor policy RMW; no mode/status backend.
# Physical register locations are documented; individual field identity is not claimed.
MASKS.update({0x3204:0x400000,0x3304:0x400000,0x3404:0x400000})
class GccConfig:
 def __init__(self,sensor):
  self.sensor=sensor;self.values={k:0 for k in (*MASKS,*READ_ONLY_CONFIG)}
  self.record=dict(scope=__doc__,configuration_masks={hex(k):hex(v) for k,v in MASKS.items()},accesses=[],errors=[])
  self.record['read_only_disabled_configuration']={hex(k):v for k,v in READ_ONLY_CONFIG.items()}
  from gcc_disabled_pll import DisabledPllBank
  from gcc_sdc_hclk import SdcHclk
  self.sdc_hclk=SdcHclk(self.values,sensor.clock);self.record['sdc_hclk']=self.sdc_hclk.record
  self.pll_model=DisabledPllBank();self.record['disabled_plls']=self.pll_model.record
  from gcc_sdc_apps import SdcApps
  self.sdc_apps=SdcApps(self.values,sensor.clock,getattr(self.pll_model,'vote_backend',None));self.record['sdc_apps']=self.sdc_apps.record
  from gcc_gsbi3_hclk import Gsbi3Hclk
  self.gsbi3_hclk=Gsbi3Hclk(self.values,sensor.clock);self.record['gsbi3_hclk']=self.gsbi3_hclk.record
  from gcc_gsbi3_hclk import GsbiHclkBank
  self.gsbi_hclks=GsbiHclkBank(self.values,sensor.clock,self.gsbi3_hclk);self.record['gsbi_hclks']=self.gsbi_hclks.record
 def access(self,off,write=False,value=0):
  if off not in self.values or (write and (off in READ_ONLY_CONFIG or value&~MASKS[off])):
   self.record['errors'].append(dict(offset=hex(off),write=write,value=value));raise RuntimeError('Unmodeled donor GCC configuration '+hex(off)+' value '+hex(value))
  if write:self.values[off]=value
  self.record['accesses'].append(dict(offset=hex(off),write=write,value=value if write else self.values[off]));return self.values[off]
 def read(self,off):
  l2=getattr(self,'l2_hfpll',None)
  if l2 is not None and l2.owns(off):return l2.read(off)
  qup=getattr(self,'qup_apps',None)
  if qup is not None and qup.owns(off):return qup.read(off)
  usb=getattr(self,'usb_hs1_clock',None)
  if usb is not None and usb.owns(off):return usb.read(off)
  sc0=getattr(self,'sc0_votes',None)
  if sc0 is not None and sc0.owns(off):return sc0.read(off)
  gsbi_bank=getattr(self,'gsbi_hclks',None)
  if gsbi_bank is not None and gsbi_bank.owns(off):return gsbi_bank.read(off)&~(qup.halt_bits_clear(off) if qup is not None and off in (0x2fcc,0x2fd0,0x2fd4) else 0)
  gsbi=getattr(self,'gsbi3_hclk',None)
  if gsbi is not None and gsbi.owns(off):return gsbi.read(off)
  if hasattr(self,'sdc_apps'):
   if self.sdc_apps.owns(off):
    value=self.sdc_apps.read(off);self.record['accesses'].append(dict(offset=hex(off),write=False,value=value));return value
   if off==0x2fc8:return self.sdc_hclk.read(off)&~self.sdc_apps.halt_bits_clear()&~(usb.halt_bits_clear() if usb is not None else 0)
  if hasattr(self,'sdc_hclk') and self.sdc_hclk.owns(off):return self.sdc_hclk.read(off)
  pll=getattr(self,'pll_model',None)
  if pll is not None and pll.owns(off):return pll.read(off)
  if off in self.values:return self.access(off)
  if off>=0x3600:return self.sensor.read(off)
  return self.access(off)
 def write(self,off,value):
  l2=getattr(self,'l2_hfpll',None)
  if l2 is not None and l2.owns(off):return l2.write(off,value)
  qup=getattr(self,'qup_apps',None)
  if qup is not None and qup.owns(off):return qup.write(off,value)
  usb=getattr(self,'usb_hs1_clock',None)
  if usb is not None and usb.owns(off):return usb.write(off,value)
  sc0=getattr(self,'sc0_votes',None)
  if sc0 is not None and sc0.owns(off):return sc0.write(off,value)
  gsbi_bank=getattr(self,'gsbi_hclks',None)
  if gsbi_bank is not None and gsbi_bank.owns(off):return gsbi_bank.write(off,value)
  gsbi=getattr(self,'gsbi3_hclk',None)
  if gsbi is not None and gsbi.owns(off):return gsbi.write(off,value)
  for index,host in getattr(self,'sdcc_ports',{}).items():
   if off==0x2830+0x20*(index-1):
    result=self.access(off,True,value);host.reset(bool(value&1));return result
  if off==0x2830 and getattr(self,'sdcc_idle',None) is not None:
   result=self.access(off,True,value);self.sdcc_idle.reset(bool(value&1));return result
  if hasattr(self,'sdc_apps') and self.sdc_apps.owns(off):return self.sdc_apps.write(off,value)
  if hasattr(self,'sdc_hclk') and self.sdc_hclk.owns(off):return self.sdc_hclk.write(off,value)
  pll=getattr(self,'pll_model',None)
  if pll is not None and pll.owns(off):return pll.write(off,value)
  if off in self.values:return self.access(off,True,value)
  if off>=0x3600:return self.sensor.write(off,value)
  return self.access(off,True,value)
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());bus=g.get('tsens_bus');u=g['u']
 if p['expected_estimate']!=g['kernel_instruction_estimate'] or g.get('kernel_debug_events') or bus is None or hasattr(bus,'aliases'):raise ValueError('GCC config checkpoint mismatch')
 from arm_fault_diagnostics import describe_mapping
 from armv7_mmu import debug_read
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0
 if u.reg_read(UC_ARM_REG_PC)!=0x85c4d1d0 or u.reg_read(UC_ARM_REG_R0)!=0x83ad4190:raise ValueError('Not reviewed GCC config accessor')
 aliases=[bus.virtual,0x83ad2000]
 for base in aliases:
  for off in range(0,0x4000,4096):
   if int(describe_mapping(u,base+off,True,4).get('physical_address','0'),16)!=0x900000+off:raise ValueError('Unverified GCC alias page')
 import donor_gcc_bus
 updated=importlib.reload(donor_gcc_bus).GccBus.access;held=type(bus).access
 if held.__closure__ or updated.__closure__:raise ValueError('GCC accessor callback closure mismatch')
 before=hashlib.sha256(bytes(u.mem_read(0x900000,0x4000))).hexdigest()
 held.__code__=updated.__code__;bus.aliases=aliases;bus.model=GccConfig(g['tsens_model'])
 bus.record['approved_virtual_aliases']=[hex(x) for x in aliases]
 g['out']['gcc_config_model']=bus.model.record
 g['out']['gcc_config_install']=dict(estimate=g['kernel_instruction_estimate'],backing_sha256=before,scope='Same retained CPU, sensor and physical RAM; added verified accessor alias and finite configuration latches only')
 assert hashlib.sha256(bytes(u.mem_read(0x900000,0x4000))).hexdigest()==before
 PLAN.rename(PLAN.with_suffix('.applied.json'))

def apply_sdc_plan(g):
 path=Path(__file__).resolve().parent/'live-sdc-hwcg-plan.json'
 if not path.exists():return
 p=json.loads(path.read_text());bus=g.get('tsens_bus');u=g['u']
 from unicorn import UC_HOOK_CODE
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0
 from armv7_mmu import debug_read
 if p['expected_estimate']!=g['kernel_instruction_estimate'] or g.get('kernel_debug_events') or bus is None or u.reg_read(UC_ARM_REG_PC)!=0x85c4d1d0 or u.reg_read(UC_ARM_REG_R0)!=0x83ad4820:raise ValueError('Not reviewed SDC1 configuration stop')
 if debug_read(u,0x85c58262,12)!=bytes.fromhex('50ea04012846f4f7baff0120'):raise ValueError('SDC1 HWCG native sequence changed')
 import donor_gcc_config
 updated=importlib.reload(donor_gcc_config).GccConfig
 m=bus.model;held=type(m).access
 if held.__closure__ or updated.access.__closure__:raise ValueError('GCC callback ABI mismatch')
 held.__code__=updated.access.__code__;m.values[0x2820]=0
 m.record['configuration_masks']['0x2820']='0x40'
 record=dict(installed_at=g['kernel_instruction_estimate'],scope='SDC1 HCLK HWCG bit6 latch only, source starts disabled; no SD transfer/output clock/status backend',completed=False)
 g['out']['sdc1_hwcg_fix']=record
 def stop_after_store(uc,address,size,data):
  if m.values[0x2820]!=0x40:raise RuntimeError('SDC1 HWCG store did not complete as expected')
  record.update(completed=True,stopped_at=hex(address),estimate=g['kernel_instruction_estimate'],value='0x40')
  g['stop_reason_override']='SDC1 HWCG configuration completed; requested pause boundary'
  uc.emu_stop();uc.hook_del(handle[0])
 handle=[u.hook_add(UC_HOOK_CODE,stop_after_store,begin=0x85c5826c,end=0x85c5826c)]
 path.rename(path.with_suffix('.applied.json'))
