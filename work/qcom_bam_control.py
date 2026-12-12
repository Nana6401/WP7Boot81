"""BAM legacy-register control model with explicit virtual capabilities.

Layout/reference: cached register-reference/bam_dma_linux.c (bam_v1_3).
No descriptor execution, transfer data or completion events are modeled.
"""
import json
from pathlib import Path
from unicorn.arm_const import UC_ARM_REG_PC
PLAN=Path(__file__).resolve().parent/'live-bam-control-plan.json'
UPGRADE_PLAN=Path(__file__).resolve().parent/'live-bam-pipe-plan.json'
FIFO_PLAN=Path(__file__).resolve().parent/'live-bam-fifo-plan.json'
BASE=0x12402000
FIELDS={0xf80:'ctrl',0xf88:'threshold',0xf90:'irq_mask',0xf94:'irq_status',0xf9c:'irq_enable',0xffc:'config'}

class BamControl:
 def __init__(self,pipes=16,ees=1,revision=0x13):
  if not 1<=pipes<=31 or not 1<=ees<=15 or not 8<=revision<=0x2f:raise ValueError('Invalid virtual BAM capabilities')
  self.profile=dict(pipes=pipes,ees=ees,revision=revision,secured=False,origin='Explicit virtual test profile, not measured donor or Lumia 800 capabilities')
  self.state={name:0 for name in FIELDS.values()}
  self.pipes=[dict(ctrl=0,reset=0,irq_status=0,irq_enable=0) for _ in range(pipes)]
  self.fifos=[dict(desc_addr=0,desc_bytes=0,data_addr=0,data_bytes=0,event_dest=0,event_threshold=0,consumer=0) for _ in range(pipes)]
  self.record=dict(profile=self.profile,state=self.state,pipes=self.pipes,fifos=self.fifos,accesses=[],errors=[],scope='Global, pipe and FIFO configuration only; no descriptor execution or fabricated transfer completion')
 def fifo(self,offset):
  if not 0x1000<=offset<0x1000+self.profile['pipes']*0x40:return None
  index,reg=divmod(offset-0x1000,0x40)
  if reg not in (0,0x18,0x1c,0x20,0x24,0x28,0x2c):return None
  return index,self.fifos[index],reg
 def pipe(self,offset):
  if not 0<=offset<self.profile['pipes']*0x80:return None
  index,reg=divmod(offset,0x80)
  if reg not in (0,4,0x10,0x14,0x18):return None
  return self.pipes[index],reg
 def check(self,offset,size):
  if size!=4 or offset&3 or not 0<=offset<8192:raise RuntimeError('Unsupported BAM access width/alignment/range')
 def log(self,u,op,offset,value):
  self.record['access_count']=self.record.get('access_count',len(self.record['accesses']))+1
  self.record['accesses'].append(dict(operation=op,offset=hex(offset),value=value,pc=hex(u.reg_read(UC_ARM_REG_PC))))
  if len(self.record['accesses'])>2048:del self.record['accesses'][:-2048]
 def read(self,u,offset,size,data):
  try:
   self.check(offset,size)
   fifo=self.fifo(offset)
   if fifo:
    index,f,reg=fifo
    if reg==0x18:
     if not hasattr(self,'dma_backend'):raise RuntimeError('BAM event doorbell read unsupported')
     value=f.get('producer',0);self.log(u,'read',offset,value);return value
    value=(f['data_bytes']<<16)|f['desc_bytes'] if reg==0x20 else f[{0:'consumer',0x1c:'desc_addr',0x24:'data_addr',0x28:'event_threshold',0x2c:'event_dest'}[reg]]
    self.log(u,'read',offset,value);return value
   pipe=self.pipe(offset)
   if pipe:
    p,reg=pipe
    if reg==0x14:raise RuntimeError('Write-only BAM pipe IRQ clear')
    value=p[{0:'ctrl',4:'reset',0x10:'irq_status',0x18:'irq_enable'}[reg]]
   elif offset==0xf84:value=self.profile['revision']|(self.profile['ees']<<8)
   elif offset==0xfbc:value=self.profile['pipes']
   elif offset in FIELDS:value=self.state[FIELDS[offset]]
   elif offset in (0xf8c,0xfb0):
    value=self.dma_backend.irq_sources() if hasattr(self,'dma_backend') else ((1<<31) if self.state['irq_status']&self.state['irq_enable'] else 0)
    if offset==0xf8c:value&=self.state['irq_mask']
   else:raise RuntimeError('Unmodeled BAM read '+hex(offset))
   self.log(u,'read',offset,value);return value
  except RuntimeError as error:self.record['errors'].append(dict(operation='read',offset=hex(offset),error=str(error)));raise
 def write(self,u,offset,size,value,data):
  try:
   self.check(offset,size)
   fifo=self.fifo(offset)
   if fifo:
    index,f,reg=fifo
    if reg==0x18:
     if not hasattr(self,'dma_backend'):raise RuntimeError('BAM descriptor submission requires a transfer engine; pipe '+str(index))
     self.dma_backend.doorbell(index,value);self.log(u,'write',offset,value);return
    if reg==0:raise RuntimeError('BAM consumer offset is read-only')
    if self.state['ctrl']&1 or self.pipes[index]['reset']:raise RuntimeError('BAM FIFO configuration while reset')
    candidate=dict(f)
    if reg==0x20:
     desc=value&0xffff;data_size=value>>16
     if desc&7 or data_size&7:raise RuntimeError('Unaligned BAM FIFO size')
     candidate.update(desc_bytes=desc,data_bytes=data_size)
    else:
     if reg in (0x1c,0x24) and value&7:raise RuntimeError('Unaligned BAM FIFO address')
     if reg==0x2c and value&3:raise RuntimeError('Unaligned BAM event address')
     if reg==0x28 and value&~0xffff:raise RuntimeError('Unsupported BAM event threshold')
     candidate[{0x1c:'desc_addr',0x24:'data_addr',0x28:'event_threshold',0x2c:'event_dest'}[reg]]=value
    if any(candidate[a]+candidate[n]>1<<32 for a,n in [('desc_addr','desc_bytes'),('data_addr','data_bytes')]):raise RuntimeError('BAM FIFO address overflow')
    self.log(u,'write',offset,value);f.update(candidate);return
   pipe=self.pipe(offset)
   if pipe:
    p,reg=pipe
    masks={0:0x2a,4:1,0x14:0x7f,0x18:0x7f}
    if reg not in masks or value&~masks[reg]:raise RuntimeError('Unsupported BAM pipe control/bits')
    if reg!=4 and (p['reset'] or self.state['ctrl']&1):raise RuntimeError('BAM pipe configuration while reset')
    self.log(u,'write',offset,value)
    if reg==4:
     if value:
      for key in p:p[key]=0
      for key in self.fifos[offset//0x80]:self.fifos[offset//0x80][key]=0
     p['reset']=value
    elif reg==0x14:p['irq_status']&=~value
    else:p[{0:'ctrl',0x18:'irq_enable'}[reg]]=value
    if hasattr(self,'dma_backend'):self.dma_backend.update_irq()
    return
   masks={0xf80:3,0xf88:0xffff,0xf90:((1<<self.profile['pipes'])-1)|(1<<31),0xf98:((1<<self.profile['pipes'])-1)|0x1e,0xf9c:0x1e,0xffc:0x0ffff804}
   if offset not in masks or value&~masks[offset]:raise RuntimeError('Unmodeled BAM write/bits '+hex(offset)+'='+hex(value))
   if offset!=0xf80 and self.state['ctrl']&1:raise RuntimeError('BAM configuration while reset asserted')
   self.log(u,'write',offset,value)
   if offset==0xf80 and value&1:
    for key in self.state:self.state[key]=0
    for p in self.pipes:
     for key in p:p[key]=0
    for f in self.fifos:
     for key in f:f[key]=0
    self.state['ctrl']=1
   elif offset==0xf98:self.state['irq_status']&=~value
   else:self.state[FIELDS[offset]]=value
   if hasattr(self,'dma_backend'):self.dma_backend.update_irq()
  except RuntimeError as error:self.record['errors'].append(dict(operation='write',offset=hex(offset),value=value,error=str(error)));raise

def apply_plan(g):
 if not PLAN.exists() or g.get('bam_control_model') is not None:return None
 plan=json.loads(PLAN.read_text());u=g['u']
 if g['kernel_instruction_estimate']!=plan['checkpoint_instructions'] or g.get('kernel_debug_events'):raise ValueError('BAM plan does not match held CPU')
 faults=g['out']['faults']
 if not faults or faults[-1]['address']!='0x12402f80' or faults[-1]['pc']!='0x803ae2fe':raise ValueError('Not the verified BAM control stop')
 if any(a<BASE+4096 and BASE<=b for a,b,p in u.mem_regions()):raise ValueError('BAM MMIO overlaps backing')
 m=BamControl(**plan['profile']);u.mmio_map(BASE,4096,m.read,None,m.write,None)
 g['bam_control_model']=m;g['out']['bam_control_model']=m.record
 g['out']['bam_control_install']=dict(plan_id=plan['plan_id'],checkpoint_instructions=g['kernel_instruction_estimate'],mapped_page=hex(BASE),scope='Explicit MMIO control/profile; no guest PC, PTE, register or instruction-clock changes')
 return m.record

def apply_fifo_upgrade(g,plan=None):
 if plan is None:
  if not FIFO_PLAN.exists():return None
  plan=json.loads(FIFO_PLAN.read_text())
 if g['out'].get('bam_fifo_upgrade',{}).get('plan_id')==plan['plan_id']:return None
 old=g.get('bam_control_model');u=g['u']
 if old is None or g['kernel_instruction_estimate']!=plan['checkpoint_instructions'] or g.get('kernel_debug_events'):raise ValueError('BAM FIFO plan mismatch')
 fault=g['out']['faults'][-1]
 if fault['address']!='0x1240301c' or fault['pc']!='0x803ae91e':raise ValueError('Not the verified FIFO configuration stop')
 if any(a<BASE+8192 and BASE+4096<=b for a,b,p in u.mem_regions()):raise ValueError('BAM FIFO page overlaps existing backing')
 m=BamControl(**{k:old.profile[k] for k in ['pipes','ees','revision']})
 m.state=old.state;m.profile=old.profile;m.pipes=old.pipes;m.record=old.record
 u.mem_unmap(BASE,4096)
 try:u.mmio_map(BASE,8192,m.read,None,m.write,None)
 except Exception:
  u.mmio_map(BASE,4096,old.read,None,old.write,None);raise
 m.record['fifos']=m.fifos;m.record['scope']='Global, pipe and FIFO configuration only; DMA submissions stop explicitly'
 g['bam_control_model']=m;g['out']['bam_control_model']=m.record
 g['out']['bam_fifo_upgrade']=dict(plan_id=plan['plan_id'],checkpoint_instructions=g['kernel_instruction_estimate'],mapped_bytes=8192,global_pipe_profile_and_history_preserved=True,scope='Owned MMIO extended by one previously unbacked page; no CPU/PTE/data result changes')
 return m.record

def apply_upgrade(g,plan=None):
 if plan is None:
  if not UPGRADE_PLAN.exists():return None
  plan=json.loads(UPGRADE_PLAN.read_text())
 old=g.get('bam_control_model')
 if g['out'].get('bam_pipe_upgrade',{}).get('plan_id')==plan['plan_id']:return None
 if old is None or g['kernel_instruction_estimate']!=plan['checkpoint_instructions'] or g.get('kernel_debug_events'):raise ValueError('BAM pipe plan mismatch')
 if g['out']['stop_reason']!='Kernel probe: Unmodeled BAM write/bits 0x4=0x1':raise ValueError('Not the verified pipe-reset stop')
 if g['out']['bam_control_install']['mapped_page']!=hex(BASE):raise ValueError('Not the owned BAM MMIO page')
 m=BamControl(**{k:old.profile[k] for k in ['pipes','ees','revision']})
 # Transfer existing mutable state/history by identity. The formerly unmodeled
 # pipes begin in the declared reset state; global state is not reset.
 m.state=old.state;m.profile=old.profile;m.record=old.record
 u=g['u'];u.mem_unmap(BASE,4096)
 try:u.mmio_map(BASE,4096,m.read,None,m.write,None)
 except Exception:
  u.mmio_map(BASE,4096,old.read,None,old.write,None);raise
 m.record['pipes']=m.pipes;m.record['fifos']=m.fifos;m.record['scope']='Global and pipe configuration only; no descriptor execution or transfer completion'
 g['bam_control_model']=m;g['out']['bam_control_model']=m.record
 g['out']['bam_pipe_upgrade']=dict(plan_id=plan['plan_id'],checkpoint_instructions=g['kernel_instruction_estimate'],global_state_preserved=True,profile_preserved=True,scope='Owned MMIO callbacks replaced with preserved register state; no CPU/PTE/data result changes')
 return m.record
