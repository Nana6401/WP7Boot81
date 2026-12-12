"""Read-only active-bugcheck detection and an internal KeBugCheck2 entry stop."""
import json,struct,hashlib
from pathlib import Path
BASE=0x80c15000
ACTIVE_RVA=0x1da890
DATA_RVA=0x1da8a0
ENTRY_RVA=0x17f260
ROOT=Path(__file__).resolve().parents[1]
KERNEL=ROOT/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe'
KERNEL_SHA='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
PLAN=Path(__file__).with_name('live-bugcheck-observer-5000m.json')

def active(g):
 from armv7_mmu import debug_read
 from unicorn import UcError
 if int(g.get('kernel_entry',{}).get('image_base','0'),16)!=BASE:return None
 try:
  flag=struct.unpack('<I',debug_read(g['u'],BASE+ACTIVE_RVA,4))[0]
  if not flag:return None
  words=struct.unpack('<5I',debug_read(g['u'],BASE+DATA_RVA,20))
 except (ValueError,UcError):return None
 if not words[0]:return None
 return dict(active=flag,code=hex(words[0]),parameters=[hex(x) for x in words[1:]],active_address=hex(BASE+ACTIVE_RVA),data_address=hex(BASE+DATA_RVA))

class Watch:
 def __init__(self,g):self.g=g
 def entry(self,u,address,size,data):
  from armv7_mmu import debug_read
  from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_SP
  g=self.g
  event=dict(point='KeBugCheck2 internal entry',pc=hex(address),code=hex(u.reg_read(UC_ARM_REG_R0)),parameters=[hex(u.reg_read(r)) for r in (UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)],scope='Host observation of native guest fatal entry; stopped before execution, no guest register or memory changes')
  try:event['parameters'].append(hex(struct.unpack('<I',debug_read(u,u.reg_read(UC_ARM_REG_SP),4))[0]))
  except Exception:event['fourth_parameter_unreadable']=True
  g.setdefault('kernel_debug_events',[]).append(event);g['stop_reason_override']='Guest internal KeBugCheck2 entry';u.emu_stop()

def install(g):
 if g.get('internal_bugcheck_watch'):return
 import pefile
 from unicorn import UC_HOOK_CODE
 from armv7_mmu import debug_read
 if hashlib.sha256(KERNEL.read_bytes()).hexdigest()!=KERNEL_SHA:raise ValueError('Bugcheck observer kernel build mismatch')
 pe=pefile.PE(str(KERNEL));signature=pe.get_data(ENTRY_RVA,12)
 if debug_read(g['u'],BASE+ENTRY_RVA,12)!=signature:raise ValueError('Internal bugcheck entry bytes mismatch')
 watch=Watch(g);watch.hook=g['u'].hook_add(UC_HOOK_CODE,watch.entry,begin=BASE+ENTRY_RVA,end=BASE+ENTRY_RVA);g['internal_bugcheck_watch']=watch

def apply_plan(g):
 if not PLAN.exists():return
 from checkpoint_codec import architectural_state,device_fingerprints
 from unicorn.arm_const import UC_ARM_REG_PC
 if json.loads(PLAN.read_text())!={'count':4975266224} or g['kernel_instruction_estimate']!=4975266224 or g.get('kernel_debug_events'):raise ValueError('Fatal audit boundary mismatch')
 state=active(g)
 if state!={'active':3,'code':'0x7e','parameters':['0xc0000005','0x1','0x83ae7db8','0x83ae7bb8'],'active_address':'0x80def890','data_address':'0x80def8a0'}:raise ValueError('Guest fatal state differs from reviewed audit')
 before=(architectural_state(g['u']),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 install(g)
 assert before==(architectural_state(g['u']),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 event=dict(point='Read-only active bugcheck audit',observed_pc=hex(g['u'].reg_read(UC_ARM_REG_PC)),estimated_instructions=g['kernel_instruction_estimate'],**state,scope='Existing guest crash state observed after internal fatal entry; historical events and guest memory/registers unchanged')
 g['kernel_debug_events'].append(event);g['out']['active_bugcheck_audit']=event
 g['out']['stop_reason']='Guest bugcheck 0x7e confirmed by read-only audit; crash dump paused'
 g['stop_reason_override']=g['out']['stop_reason']
 PLAN.rename(PLAN.with_suffix('.applied.json'))
