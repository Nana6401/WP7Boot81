"""Track portable callback registrations, never serialize native hook pointers."""
from unicorn import Uc
_HOOK_ADD=Uc.hook_add
_HOOK_DEL=Uc.hook_del
_MMIO_MAP=Uc.mmio_map
_INSTALLED=False

def hook_add(self,htype,callback,user_data=None,begin=1,end=0,*args,**kwargs):
 handle=_HOOK_ADD(self,htype,callback,user_data,begin,end,*args,**kwargs)
 if not hasattr(self,'_checkpoint_hooks'):self._checkpoint_hooks={}
 self._checkpoint_hooks[handle]=(htype,callback,user_data,begin,end,args,kwargs)
 return handle

def hook_del(self,handle):
 _HOOK_DEL(self,handle)
 getattr(self,'_checkpoint_hooks',{}).pop(handle,None)

def mmio_map(self,address,size,read_cb,read_ud,write_cb,write_ud):
 _MMIO_MAP(self,address,size,read_cb,read_ud,write_cb,write_ud)
 if not hasattr(self,'_checkpoint_mmio'):self._checkpoint_mmio={}
 self._checkpoint_mmio[(address,address+size)]=(read_cb,read_ud,write_cb,write_ud)

def enable_tracking():
 global _INSTALLED
 if not _INSTALLED:
  Uc.hook_add=hook_add;Uc.hook_del=hook_del;Uc.mmio_map=mmio_map;_INSTALLED=True

def new_engine(arch,mode,cpu_model):
 enable_tracking();u=Uc(arch,mode);u.ctl_set_cpu_model(cpu_model);return u

def restore_engine(u,state):
 from checkpoint_codec import active_reader
 from unicorn.unicorn_py3.unicorn import UcContext
 reader=active_reader();reader.engines.append(u)
 for region in state['ram']:
  u.mem_map(region['start'],region['size'],7)
  with reader.archive.open(region['entry']) as stream:
   import hashlib
   digest=hashlib.sha256();offset=0
   while True:
    chunk=stream.read(1024*1024)
    if not chunk:break
    u.mem_write(region['start']+offset,chunk);digest.update(chunk);offset+=len(chunk)
   if offset!=region['size'] or digest.hexdigest()!=region['sha256']:raise ValueError('Checkpoint RAM integrity mismatch')
  u.mem_protect(region['start'],region['size'],region['permissions'])
 for (start,end),spec in state['mmio']:
  mmio_map(u,start,end-start,*spec)
 mapping={}
 for old_handle,spec in state['hooks']:
  new_handle=hook_add(u,*spec[:5],*spec[5],**spec[6]);mapping[old_handle]=new_handle
 context=UcContext.__new__(UcContext);context.__setstate__(state['cpu']);u.context_restore(context)
 for key,value in state['attributes'].items():setattr(u,key,value)
 reader.handle_maps.append(mapping)

def save_engine(u,writer):
 from unicorn import UC_HOOK_BLOCK
 hooks=dict(getattr(u,'_checkpoint_hooks',{}));mmio=dict(getattr(u,'_checkpoint_mmio',{}))
 native=writer.native
 ignored={native.handle} if native is not None and native.u is u else set()
 if set(u._callbacks)-set(hooks)!=ignored:raise ValueError('Untracked engine hooks prevent a complete checkpoint')
 if set(u._mmio_callbacks)!=set(mmio):raise ValueError('Untracked MMIO prevents a complete checkpoint')
 if ignored:
  hooks[-1]=(UC_HOOK_BLOCK,writer.g['kernel_block'],None,1,0,(),{})
 ram=[]
 for start,end,permissions in u.mem_regions():
  pieces=[(start,end+1)]
  for lo,hi in mmio:
   split=[]
   for a,b in pieces:
    if b<=lo or a>=hi:split.append((a,b))
    else:
     if a<lo:split.append((a,lo))
     if hi<b:split.append((hi,b))
   pieces=split
  for a,b in pieces:ram.append(writer.write_ram(u,a,b-a,permissions))
 excluded={'_arch','_mode','_uch','_callbacks','_mmio_callbacks','_hook_exception','_Uc__finalizer'}
 attrs={k:v for k,v in vars(u).items() if k not in excluded and not k.startswith('_checkpoint_')}
 return dict(cpu=u.context_save().__getstate__(),ram=ram,mmio=list(mmio.items()),hooks=list(hooks.items()),attributes=attrs)
