"""Bounded donor-driver-identified BAM instances, each with independent state."""
import json
from pathlib import Path
from unicorn import UC_HOOK_MEM_READ_UNMAPPED,UC_MEM_READ_UNMAPPED
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R5
from armv7_mmu import debug_read,debug_translate
from qcom_bam_control import BamControl,BASE
PLAN=Path(__file__).resolve().parent/'live-bam-instances-plan.json'

class BamInstances:
 def __init__(self,g,limit=8):
  self.g=g;self.limit=limit;self.models={BASE:g['bam_control_model']};self.events=[]
  self.records={hex(BASE):g['bam_control_model'].record}
  g['out']['bam_instances']=self.records;g['out']['bam_instance_events']=self.events
 def add(self,base):
  if base in self.models:return self.models[base]
  if len(self.models)>=self.limit:raise RuntimeError('Bounded BAM controller-instance limit reached')
  if base&4095 or not 0x12000000<=base or base+8192>0x13000000:raise ValueError('BAM outside declared donor peripheral window')
  if any(a<base+8192 and base<b for a,b in self.g['demand_ram'].ranges):raise ValueError('BAM overlaps declared ordinary RAM')
  u=self.g['u']
  if any(a<base+8192 and base<=b for a,b,p in u.mem_regions()):raise ValueError('BAM overlaps existing backing')
  primary=self.g['bam_control_model'];m=BamControl(**{k:primary.profile[k] for k in ['pipes','ees','revision']})
  u.mmio_map(base,8192,m.read,None,m.write,None);m.record['physical_base']=hex(base)
  self.models[base]=m;self.records[hex(base)]=m.record
  self.events.append(dict(base=hex(base),scope='Separate virtual BAM discovered at exact donor control-init read; no target hardware identity claim'))
  return m
 def invalid(self,u,access,address,size,value,data):
  if access!=UC_MEM_READ_UNMAPPED or size!=4 or address&4095!=0xf80 or self.g.get('kernel_debug_events'):return False
  if u.reg_read(UC_ARM_REG_PC)!=0x803ae2fe:return False
  if debug_read(u,0x803ae2fe,4)!=bytes.fromhex('d5f8803f'):return False
  base=address-0xf80
  if debug_translate(u,u.reg_read(UC_ARM_REG_R5))!=base:return False
  if not 0x12000000<=base or base+8192>0x13000000:return False
  if any(a<base+8192 and base<b for a,b in self.g['demand_ram'].ranges):return False
  try:self.add(base)
  except (ValueError,RuntimeError) as error:
   self.events.append(dict(base=hex(base),action='rejected',error=str(error)))
   return False
  # The pre-existing diagnostic hook may already have recorded this access.
  # Keep it, but distinguish an access recovered by the explicit peripheral
  # hook from an unhandled host fault. No historical stopped record is removed.
  faults=self.g.get('faults',[])
  if faults and faults[-1].get('address')==hex(address) and faults[-1].get('pc')=='0x803ae2fe':faults[-1]['handled_by']='bounded BAM initialization MMIO provisioning'
  return True

def apply_plan(g):
 if not PLAN.exists() or g.get('bam_instance_manager') is not None:return None
 plan=json.loads(PLAN.read_text())
 if g['kernel_instruction_estimate']!=plan['checkpoint_instructions'] or g.get('kernel_debug_events'):raise ValueError('BAM instance plan mismatch')
 fault=g['out']['faults'][-1]
 if fault['address']!='0x12142f80' or fault['pc']!='0x803ae2fe':raise ValueError('Not the observed second-controller stop')
 manager=BamInstances(g);manager.add(0x12142000)
 manager.handle=g['u'].hook_add(UC_HOOK_MEM_READ_UNMAPPED,manager.invalid)
 g['bam_instance_manager']=manager
 g['out']['bam_instances_install']=dict(plan_id=plan['plan_id'],checkpoint_instructions=g['kernel_instruction_estimate'],limit=manager.limit,scope='Exact driver-init read, restricted peripheral window, ordinary-RAM exclusion; independent virtual state')
 return manager.events
