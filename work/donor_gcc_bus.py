"""Verified I/O-accessor dispatch, keeping conflicting legacy RAM backing intact.

This is a virtual bus accommodation, not a corrected physical memory map.
Native accesses outside the approved accessors fail closed in the collision.
"""
import json,struct,hashlib
from pathlib import Path
from unicorn import UC_HOOK_CODE,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R3
from armv7_mmu import debug_read,debug_translate
from arm_fault_diagnostics import describe_mapping,decode_access
from qcom_tsens import Tsens
BASE=0x900000
PLAN=Path(__file__).resolve().parent/'live-tsens-plan.json'

class GccBus:
 def __init__(self,u,model,virtual_base,read_pc=0x85c4d1d0,write_pc=0x85c4d1e0):
  self.u=u;self.model=model;self.virtual=virtual_base;self.read_pc=read_pc;self.write_pc=write_pc
  if debug_read(u,read_pc,8)!=bytes.fromhex('036800930098bde8') or debug_read(u,write_pc,4)!=bytes.fromhex('01607047'):raise ValueError('Donor GCC accessor signature mismatch')
  self.record=dict(virtual_base=hex(virtual_base),physical_base=hex(BASE),scope='Exact donor I/O accessor semantics against a virtual device; overlapping physical RAM untouched; other collision accesses stop',reads=0,writes=0,errors=[],events=[])
  self.hooks=[]
  try:
   self.hooks.append(u.hook_add(UC_HOOK_CODE,self.access,False,begin=read_pc,end=read_pc))
   self.hooks.append(u.hook_add(UC_HOOK_CODE,self.access,True,begin=write_pc,end=write_pc))
   self.hooks.append(u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,self.guard,begin=BASE,end=BASE+0x3fff))
  except Exception:
   for h in self.hooks:u.hook_del(h)
   raise
 def access(self,u,pc,size,write):
  address=u.reg_read(UC_ARM_REG_R0)
  bases=getattr(self,'aliases',[self.virtual])
  matches=[base for base in bases if base<=address<base+0x4000]
  if not matches:return
  try:
   cpsr=u.reg_read(UC_ARM_REG_CPSR)
   if size!=2 or not cpsr&32 or cpsr&((0x3f<<10)|(3<<25)|(1<<9)) or cpsr&0x1f==0x10 or address&3:raise RuntimeError('Unsupported donor I/O execution context')
   expected=bytes.fromhex('0160' if write else '0368')
   if debug_read(u,pc,2)!=expected:raise RuntimeError('Executed donor I/O instruction changed')
   off=address-matches[0];mapping=describe_mapping(u,address,write,4)
   if mapping.get('kind')!='valid_translation' or int(mapping.get('physical_address','0'),16)!=BASE+off:raise RuntimeError('Donor GCC aperture mapping/permission changed')
   if write:value=u.reg_read(UC_ARM_REG_R1);self.model.write(off,value)
   else:value=self.model.read(off);u.reg_write(UC_ARM_REG_R3,value)
   # Complete exactly the load/store architectural effects; no RAM/PTE/flags write.
   u.reg_write(UC_ARM_REG_PC,(pc+2)|1)
   self.record['writes' if write else 'reads']+=1
   self.record['events'].append(dict(pc=hex(pc),virtual=hex(address),physical=hex(BASE+off),operation='write' if write else 'read',value=value))
   if len(self.record['events'])>128:del self.record['events'][:-128]
  except RuntimeError as e:self.record['errors'].append(dict(pc=hex(pc),virtual=hex(address),error=str(e)));raise
 def guard(self,u,access,address,size,value,data):
  try:decoded=decode_access(u)
  except Exception as e:decoded=dict(decode_error=str(e))
  error=dict(pc=hex(u.reg_read(UC_ARM_REG_PC)),physical=hex(address),access=access,size=size,decoded=decoded)
  self.record['errors'].append(error)
  raise RuntimeError('Ambiguous GCC/RAM collision access outside verified donor accessor; refusing silent RAM fallback at '+hex(address))

def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u']
 if type(p.get('virtual_temperature_c')) is not int or not -40<=p['virtual_temperature_c']<=125:raise ValueError('Virtual temperature outside declared environment bounds')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or g.get('tsens_bus') is not None:raise ValueError('TSENS plan checkpoint mismatch')
 virtual=int.from_bytes(debug_read(u,0x85d08954,4),'little')
 if virtual!=0x83b15000:raise ValueError('TSENS GCC mapping moved from reviewed aperture')
 for offset in (0,0x1000,0x2000,0x3000,0x3ffc):
  if debug_translate(u,virtual+offset)!=BASE+offset:raise ValueError('TSENS page mapping does not match donor GCC')
 backing=bytes(u.mem_read(BASE,0x4000));control,threshold=struct.unpack_from('<II',backing,0x3620)
 if control!=0x04041ff9 or threshold!=0xff00ff00:raise ValueError('TSENS initial state differs from reviewed native initialization')
 flags=debug_read(u,0x85d073b8,10);slopes=struct.unpack('<10I',debug_read(u,0x85d024b0,40));offsets=struct.unpack('<10i',debug_read(u,0x85d073c8,40));codes=[]
 for flag,slope,offset in zip(flags,slopes,offsets):
  if not slope:raise ValueError('Zero donor sensor calibration slope')
  raw=(p['virtual_temperature_c']*32768-offset+slope//2)//slope
  if not 0<=raw<=255:raise ValueError('Synthetic ADC input outside donor calibration range')
  codes.append(raw)
 model=Tsens(g['instruction_clock'].now,control,threshold,codes,status_control=struct.unpack_from('<I',backing,0x3660)[0])
 model.record['profile'].update(virtual_temperature_c=p['virtual_temperature_c'],donor_sensor_flags=list(flags),donor_slopes=list(slopes),donor_offsets=list(offsets),note='ADC inputs derived for a declared virtual environment; native conversion code/calibration left unchanged')
 bus=GccBus(u,model,virtual)
 if bytes(u.mem_read(BASE,0x4000))!=backing:raise RuntimeError('TSENS installation changed backing RAM')
 g['tsens_bus']=bus;g['tsens_model']=model;g['out']['tsens_bus']=bus.record;g['out']['tsens_model']=model.record
 g['out']['tsens_install']=dict(checkpoint=g['kernel_instruction_estimate'],backing_sha256=hashlib.sha256(backing).hexdigest(),physical_collision_preserved=True,scope='Virtual accessor dispatch only; no corrected physical map or phone sensor measurement')
 PLAN.rename(PLAN.with_name('live-tsens-plan.applied.json'))

def apply_status_upgrade(g):
 path=Path(__file__).resolve().parent/'live-tsens-status-plan.json'
 if not path.exists():return
 p=json.loads(path.read_text());m=g.get('tsens_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None:raise ValueError('TSENS status upgrade checkpoint mismatch')
 if g['out']['stop_reason']!='Kernel probe: Unmodeled GCC/TSENS read 0x3660' or m.control!=0x04041ff8 or hasattr(m,'status_control'):raise ValueError('Not the reviewed sensor status-control stop')
 import importlib,inspect,qcom_tsens
 new=importlib.reload(qcom_tsens).Tsens;cls=type(m)
 pairs=[(getattr(cls,n),getattr(new,n)) for n in ('read','write')]
 for old,updated in pairs:
  if old.__closure__ or updated.__closure__ or old.__globals__ is not updated.__globals__ or inspect.signature(old)!=inspect.signature(updated):raise ValueError('TSENS callback hot-update ABI mismatch')
 mask=int.from_bytes(g['u'].mem_read(BASE+0x3660,4),'little')
 if mask&~15:raise ValueError('Unreviewed TSENS status-control state')
 previous=list(m.codes);profile=m.record['profile'];codes=[]
 for slope,offset in zip(profile['donor_slopes'],profile['donor_offsets']):
  if not slope:raise ValueError('Zero sensor slope')
  code=(profile['virtual_temperature_c']*32768-offset+slope//2)//slope
  if not 0<=code<=255:raise ValueError('Invalid synthetic sensor input')
  codes.append(code)
 cls.alarms=new.alarms;cls.require_no_irq=new.require_no_irq
 for old,updated in pairs:old.__code__=updated.__code__;old.__defaults__=updated.__defaults__
 m.status_control=mask;m.record['status_control']=mask;m.codes[:]=codes;profile['alarm_irq_supported']=False
 m.record['status_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],previous_adc_codes=previous,note='Model status masks and declare synthetic inputs for all physical channels; native sensor-use flags unchanged')
 path.rename(path.with_name('live-tsens-status-plan.applied.json'))
