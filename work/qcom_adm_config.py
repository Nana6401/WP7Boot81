"""Donor ADM channel configuration only; no DMA engine or transfer completion.

Register layout: local LK msm_shared/dmov.h extended SD1 0x20800,
DMOV_CONFIG 0x300 + 4*channel. No target Lumia 800 address assertion.
"""
from pathlib import Path
import json
from unicorn.arm_const import UC_ARM_REG_PC
PLAN=Path(__file__).resolve().parent/'live-adm-config-plan.json'
BASE=0x18320000

class AdmConfig:
 def __init__(self):
  self.config=[0]*16
  self.record=dict(scope='Donor channel configuration MMIO only; no DMA submission, data transfer or completion modeled',base=hex(BASE),config=self.config,accesses=[],errors=[])
 def channel(self,offset,size):
  if size!=4 or offset&3 or not 0xb00<=offset<0xb40:raise RuntimeError('Unmodeled ADM register or access width: '+hex(offset)+'/'+str(size))
  return (offset-0xb00)//4
 def read(self,u,offset,size,data):
  try:
   ch=self.channel(offset,size);value=self.config[ch]
   self.record['accesses'].append(dict(operation='read',channel=ch,value=value,pc=hex(u.reg_read(UC_ARM_REG_PC))))
   return value
  except RuntimeError as error:
   self.record['errors'].append(dict(operation='read',offset=hex(offset),size=size,error=str(error)));raise
 def write(self,u,offset,size,value,data):
  try:
   ch=self.channel(offset,size)
   if value&~7:raise RuntimeError('Unsupported ADM configuration bits '+hex(value))
   self.config[ch]=value
   self.record['accesses'].append(dict(operation='write',channel=ch,value=value,pc=hex(u.reg_read(UC_ARM_REG_PC))))
  except RuntimeError as error:
   self.record['errors'].append(dict(operation='write',offset=hex(offset),size=size,value=value,error=str(error)));raise

def apply_plan(g):
 if not PLAN.exists():return None
 plan=json.loads(PLAN.read_text())
 if g.get('adm_config_model') is not None:return None
 if g['kernel_instruction_estimate']!=plan['checkpoint_instructions'] or g.get('kernel_debug_events'):raise ValueError('ADM plan does not match held CPU')
 u=g['u'];faults=g['out']['faults']
 if not faults or faults[-1]['address']!='0x18320b00' or faults[-1]['pc']!='0x803a205a':raise ValueError('Not the verified ADM configuration stop')
 if any(a<BASE+4096 and BASE<=b for a,b,p in u.mem_regions()):raise ValueError('ADM MMIO overlaps existing backing')
 model=AdmConfig();u.mmio_map(BASE,4096,model.read,None,model.write,None)
 g['adm_config_model']=model;g['out']['adm_config_model']=model.record
 g['out']['adm_config_install']=dict(plan_id=plan['plan_id'],checkpoint_instructions=g['kernel_instruction_estimate'],mapped_page=hex(BASE),scope='Explicit peripheral callbacks; no ordinary-RAM aperture and no guest PC/PTE/register change')
 return model.record
