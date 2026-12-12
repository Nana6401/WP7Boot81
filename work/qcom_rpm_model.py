"""Bounded legacy MSM8930 RPM transport with an explicit virtual clock backend.

Register IDs follow cached rpm-mirror-rpm-8930.h and devices-8930.c.
This does not execute the donor RPM firmware or control Lumia 800 hardware.
"""
import json,copy
from pathlib import Path
from unicorn.arm_const import UC_ARM_REG_PC
from qcom_mpm_config import MpmConfig
BASE=0x00108000
IPC_BASE=0x02011000
ACK_IRQ=51
PLAN=Path(__file__).resolve().parent/'live-rpm-plan.json'
# select -> (request word, status word, virtual resource name, boolean vote)
RESOURCES={3:(18,8,'rpm_control',False),5:(25,9,'cxo',True),6:(26,10,'pxo',True),
 8:(27,11,'apps_fabric',False),9:(28,12,'system_fabric',False),
 10:(29,13,'mm_fabric',False),11:(30,14,'daytona_fabric',False),
 12:(31,15,'sfpb',False),13:(32,16,'cfpb',False),
 14:(33,17,'mmfpb',False),16:(34,18,'ebi1',False)}

class VirtualClockVotes:
 """Logical clock/control votes only; no physical clock or sleep side effect."""
 def __init__(self):self.votes={'1':{},'2':{}}
 def prepare(self,context,selected,request,initialized):
  candidate=copy.deepcopy(self.votes);ack={}
  for selector in selected:
   if selector not in RESOURCES:raise RuntimeError('Unsupported RPM resource selector '+str(selector))
   target,status,name,boolean=RESOURCES[selector]
   if target not in initialized:raise RuntimeError('RPM selected resource has no initialized request word')
   value=request[target]
   if name=='rpm_control':
    if value&~0x16:raise RuntimeError('Unsupported virtual RPM control bits')
   elif (boolean and value not in (0,1)) or (not boolean and value>4000000 and not (name=='daytona_fabric' and value==0xffffffff)):raise RuntimeError('RPM clock vote exceeds declared virtual profile')
   candidate[str(context)][name]=value;ack[target]=value
  return candidate,ack

class RpmModel:
 def __init__(self,gic,version=(3,0,0)):
  if len(version)!=3 or any(type(v) is not int or not 0<=v<=0xffffffff for v in version):raise ValueError('Invalid RPM virtual API version')
  self.gic=gic;self.version=tuple(version);self.backend=VirtualClockVotes()
  self.ctrl=[0]*31;self.request=[0]*189;self.ack=[0]*189;self.initialized=set();self.sequence=0
  self.mpm=MpmConfig()
  self.profile=dict(api_version=list(version),origin='Explicit virtual protocol implementation, not a measured firmware response',backend='Logical clock and latched RPM control votes; no physical clock/regulator or low-power side effects',rpm_control_mask=0x16,opaque_daytona_vote=0xffffffff,opaque_vote_scope='Raw donor daytona request retained; maximum-marker interpretation unconfirmed; no effective frequency or hardware side effect',consumes_request=True,max_clock_vote_khz=4000000,supported_selectors=sorted(RESOURCES),ack_irq=ACK_IRQ)
  self.record=dict(profile=self.profile,control=self.ctrl,request=self.request,ack=self.ack,clock_votes=self.backend.votes,sequence=0,access_count=0,accesses=[],transactions=[],errors=[])
  self.record['mpm']=self.mpm.record
 def check(self,offset,size):
  if size!=4 or offset&3 or not 0<=offset<4096:raise RuntimeError('Unsupported RPM access width/alignment/range')
 def log(self,u,operation,offset,value):
  self.record['access_count']+=1
  self.record['accesses'].append(dict(operation=operation,offset=hex(offset),value=value,pc=hex(u.reg_read(UC_ARM_REG_PC))))
  if len(self.record['accesses'])>256:del self.record['accesses'][0]
 def error(self,operation,offset,error):
  self.record['errors'].append(dict(operation=operation,offset=hex(offset),error=str(error)))
  if len(self.record['errors'])>32:del self.record['errors'][0]
 def status(self,index):
  if index<3:return self.version[index]
  if 3<=index<=6:
   return sum(1<<(sel%32) for sel in RESOURCES if sel//32==index-3)
  if index==7:return self.sequence
  for target,status,name,boolean in RESOURCES.values():
   if index==status:return self.backend.votes['1'].get(name,0)
  raise RuntimeError('Unsupported firmware-owned RPM status word '+str(index))
 def read(self,u,offset,size,data):
  try:
   self.check(offset,size)
   if self.mpm.contains(offset):value=self.mpm.read(offset,size)
   elif offset<0x400:value=self.status(offset//4)
   elif 0x400<=offset<0x47c:value=self.ctrl[(offset-0x400)//4]
   elif 0x600<=offset<0x600+len(self.request)*4:value=self.request[(offset-0x600)//4]
   elif 0xa00<=offset<0xa00+len(self.ack)*4:value=self.ack[(offset-0xa00)//4]
   else:raise RuntimeError('Unmodeled RPM register read '+hex(offset))
   self.log(u,'read',offset,value);return value
  except RuntimeError as error:self.error('read',offset,error);raise
 def write(self,u,offset,size,value,data):
  try:
   self.check(offset,size)
   if not 0<=value<=0xffffffff:raise RuntimeError('Invalid RPM register value')
   if self.mpm.contains(offset):self.mpm.write(offset,size,value)
   elif 0x400<=offset<0x47c:
    index=(offset-0x400)//4
    if index<3:
     if self.ctrl[15]:raise RuntimeError('RPM version write while acknowledgement pending')
    elif 3<=index<=10:
     if index==3 and value not in (0,1,2):raise RuntimeError('Unsupported RPM request context')
     if index!=3 and value:raise RuntimeError('Unsupported higher RPM context word')
     if self.ctrl[15]:raise RuntimeError('RPM request staging while acknowledgement pending')
    elif 11<=index<=14:
     if self.ctrl[15]:raise RuntimeError('RPM request staging while acknowledgement pending')
    elif 15<=index<=30:
     if value:raise RuntimeError('Firmware-owned RPM acknowledgement permits zero clear only')
    else:raise RuntimeError('Unsupported RPM control register')
    self.ctrl[index]=value
    if index==15:self.gic.set_line(ACK_IRQ,False)
   elif 0x600<=offset<0x600+len(self.request)*4:
    if self.ctrl[15]:raise RuntimeError('RPM request staging while acknowledgement pending')
    index=(offset-0x600)//4;self.request[index]=value;self.initialized.add(index)
   else:raise RuntimeError('RPM status/ack data or unknown register is not software-writable')
   self.log(u,'write',offset,value)
  except RuntimeError as error:self.error('write',offset,error);raise
 def ipc_read(self,u,offset,size,data):
  aux=getattr(self,'l2_aux_select',None)
  if offset==0x28 and aux is not None:return aux.read(size)
  raise RuntimeError('RPM IPC doorbell has no modeled readable register')
 def ipc_write(self,u,offset,size,value,data):
  outbound=getattr(self,'outbound_ipc',None)
  if offset==8 and size==4 and outbound is not None and value and not value&~outbound.mask:outbound.post(value);return
  aux=getattr(self,'l2_aux_select',None)
  if offset==0x28 and aux is not None:aux.write(size,value);return
  try:
   if offset==8 and size==4 and value==2:
    self.mpm.notify();self.log(u,'mpm_ipc_write',offset,value);return
   if offset!=8 or size!=4 or value!=4:raise RuntimeError('Unsupported APCS IPC doorbell access')
   if self.ctrl[0]!=self.version[0]:raise RuntimeError('RPM software/virtual firmware API major mismatch')
   if self.ctrl[15] or any(self.ctrl[23:31]):raise RuntimeError('RPM acknowledgement must be cleared before resubmission')
   context=self.ctrl[3]
   if context not in (1,2) or any(self.ctrl[4:11]):raise RuntimeError('RPM submission requires one active/sleep context')
   selected=[i*32+bit for i,mask in enumerate(self.ctrl[11:15]) for bit in range(32) if mask&(1<<bit)]
   if not selected:raise RuntimeError('RPM submission has empty selection mask')
   if len(self.record['transactions'])>=256:raise RuntimeError('Bounded RPM transaction history limit reached')
   candidate,ack=self.backend.prepare(context,selected,self.request,self.initialized)
   # Commit only after every resource and value has been validated.
   self.backend.votes.clear();self.backend.votes.update(candidate)
   for index,v in ack.items():self.ack[index]=v
   self.ctrl[15]=context
   for i in range(8):self.ctrl[23+i]=self.ctrl[11+i] if i<4 else 0
   self.ctrl[3:15]=[0]*12
   self.sequence=(self.sequence+2)&0xffffffff;self.record['sequence']=self.sequence
   self.record['transactions'].append(dict(context=context,selectors=selected,ack_words={str(k):v for k,v in ack.items()},sequence=self.sequence,backend='virtual_resource_votes'))
   self.gic.set_line(ACK_IRQ,True);self.log(u,'ipc_write',offset,value)
  except RuntimeError as error:self.error('ipc_write',offset,error);raise

def apply_plan(g):
 if not PLAN.exists():return None
 plan=json.loads(PLAN.read_text());u=g['u']
 if g.get('rpm_model') is not None:raise ValueError('RPM already installed')
 if g['kernel_instruction_estimate']!=plan['expected_estimate'] or g.get('kernel_debug_events'):raise ValueError('RPM checkpoint mismatch')
 fault=g['out']['faults'][-1]
 if fault['pc']!='0x85c66e40' or fault['address']!='0x108400' or fault['instruction_bytes']!='c2f80054':raise ValueError('Not the verified RPM stop')
 from armv7_mmu import debug_read
 if debug_read(u,0x85c66e40,12)!=bytes.fromhex('c2f80054c2f80444c2f80884'):raise ValueError('RPM donor instruction context changed')
 for base in (BASE,IPC_BASE):
  if any(a<base+4096 and base<=b for a,b,p in u.mem_regions()):raise ValueError('RPM MMIO overlaps existing backing: '+hex(base))
 if g.get('gic_model') is None:raise ValueError('RPM requires existing GIC')
 model=RpmModel(g['gic_model'],tuple(plan['virtual_api_version']))
 u.mmio_map(BASE,4096,model.read,None,model.write,None)
 try:u.mmio_map(IPC_BASE,4096,model.ipc_read,None,model.ipc_write,None)
 except Exception:u.mem_unmap(BASE,4096);raise
 g['rpm_model']=model;g['out']['rpm_model']=model.record
 PLAN.rename(PLAN.with_name('live-rpm-plan.applied.json'))
 return model.record

def apply_upgrade(g,path=None):
 """Retain live MMIO callback identities and all staged protocol state."""
 path=Path(path) if path is not None else Path(__file__).resolve().parent/'live-rpm-control-upgrade.json'
 if not path.exists():return
 plan=json.loads(path.read_text());model=g.get('rpm_model')
 if g['kernel_instruction_estimate']!=plan['expected_estimate'] or g.get('kernel_debug_events') or model is None:raise ValueError('RPM control upgrade checkpoint mismatch')
 if g['out']['stop_reason']!='Kernel probe: Unsupported RPM resource selector 3' or model.ctrl[3]!=1 or model.ctrl[11:15]!=[8,0,0,0] or model.request[18]!=4 or model.ctrl[15] or model.record['transactions']:raise ValueError('Not the reviewed first RPM control request')
 if 3 in model.profile['supported_selectors']:raise ValueError('RPM control upgrade already installed')
 import inspect
 pairs=[(getattr(type(model),name),getattr(RpmModel,name)) for name in ('check','log','error','status','read','write','ipc_read','ipc_write')]
 pairs.append((type(model.backend).prepare,VirtualClockVotes.prepare))
 for old,new in pairs:
  if old.__globals__ is not globals() or old.__closure__ or new.__closure__ or inspect.signature(old)!=inspect.signature(new):raise ValueError('Unsupported RPM callback hot-update ABI')
 for old,new in pairs:old.__code__=new.__code__;old.__defaults__=new.__defaults__
 model.profile.update(backend='Logical clock and latched RPM control votes; no physical clock/regulator or low-power side effects',rpm_control_mask=4,supported_selectors=sorted(RESOURCES))
 path.rename(path.with_name('live-rpm-control-upgrade.applied.json'))

def apply_consumption_upgrade(g,path=None):
 path=Path(path) if path is not None else Path(__file__).resolve().parent/'live-rpm-consumption-plan.json'
 if not path.exists():return
 plan=json.loads(path.read_text());m=g.get('rpm_model')
 if g['kernel_instruction_estimate']!=plan['expected_estimate'] or g.get('kernel_debug_events') or m is None:raise ValueError('RPM consumption upgrade checkpoint mismatch')
 if len(m.record['transactions'])!=1 or m.record['transactions'][0]['selectors']!=[3] or m.ctrl[3:15]!=[1,0,0,0,0,0,0,0,8,0,0,0] or any(m.ctrl[15:31]):raise ValueError('RPM consumption repair requires the reviewed, completed first control transaction')
 if not any(a['operation']=='write' and a['offset']=='0x43c' and a['value']==0 for a in m.record['accesses']):raise ValueError('Native ACK clear not observed')
 old=type(m).ipc_write;new=RpmModel.ipc_write
 import inspect
 if old.__globals__ is not globals() or old.__closure__ or new.__closure__ or inspect.signature(old)!=inspect.signature(new):raise ValueError('RPM consumption callback ABI mismatch')
 old.__code__=new.__code__;old.__defaults__=new.__defaults__
 before=list(m.ctrl[3:15]);m.ctrl[3:15]=[0]*12;m.profile['consumes_request']=True
 m.record['consumption_repair']=dict(checkpoint=g['kernel_instruction_estimate'],previous_request_control=before,reason='Complete already acknowledged request consumption; no replay, new backend vote or IRQ')
 path.rename(path.with_name('live-rpm-consumption-plan.applied.json'))

def apply_control_bit4_upgrade(g):
 path=Path(__file__).resolve().parent/'live-rpm-bit4-plan.json'
 if not path.exists():return
 p=json.loads(path.read_text());m=g.get('rpm_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or m.profile.get('rpm_control_mask')!=4 or len(m.record['transactions'])!=1 or any(m.ctrl[3:]):raise ValueError('RPM bit4 extension checkpoint/state mismatch')
 from armv7_mmu import debug_read
 if int.from_bytes(debug_read(g['u'],0x85d08720,4),'little')!=0x14:raise ValueError('Reviewed native control word changed')
 old=type(m.backend).prepare;new=VirtualClockVotes.prepare
 import inspect
 if old.__globals__ is not globals() or old.__closure__ or new.__closure__ or inspect.signature(old)!=inspect.signature(new):raise ValueError('RPM bit4 backend ABI mismatch')
 old.__code__=new.__code__;old.__defaults__=new.__defaults__;m.profile['rpm_control_mask']=0x14
 m.record['bit4_extension']=dict(checkpoint=g['kernel_instruction_estimate'],scope='Latched virtual control bits2/4 only; no physical low-power or regulator effect')
 path.rename(path.with_name('live-rpm-bit4-plan.applied.json'))

def apply_mpm_plan(g):
 path=Path(__file__).resolve().parent/'live-mpm-config-plan.json'
 if not path.exists():return
 p=json.loads(path.read_text());m=g.get('rpm_model');u=g['u']
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or hasattr(m,'mpm') or g['out']['stop_reason']!='Kernel probe: Unmodeled RPM register read 0x9e0':raise ValueError('vMPM config plan checkpoint mismatch')
 from armv7_mmu import debug_translate
 from unicorn.arm_const import UC_ARM_REG_R0
 if u.reg_read(UC_ARM_REG_PC)!=0x85c4d1d0 or debug_translate(u,u.reg_read(UC_ARM_REG_R0))!=BASE+0x9e0:raise ValueError('Not the reviewed original vMPM read')
 import inspect
 pairs=[(getattr(type(m),n),getattr(RpmModel,n)) for n in ('read','write','ipc_write')]
 for old,new in pairs:
  if old.__globals__ is not globals() or old.__closure__ or new.__closure__ or inspect.signature(old)!=inspect.signature(new):raise ValueError('vMPM callback hot-update ABI mismatch')
 model=MpmConfig();m.mpm=model;m.record['mpm']=model.record
 for old,new in pairs:old.__code__=new.__code__;old.__defaults__=new.__defaults__
 path.rename(path.with_name('live-mpm-config-plan.applied.json'))
