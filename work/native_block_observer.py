"""Pinned host-native observer, preserving original TB estimates and IRQ phase."""
import ctypes as C,time,hashlib,json,gc,inspect
from pathlib import Path
from instruction_clock import InstructionClock
from unicorn import UcError,UC_HOOK_BLOCK,unicorn_const as uc
from unicorn.arm_const import UC_ARM_REG_CPSR
from unicorn.unicorn_py3.unicorn import uclib
ROOT=Path(__file__).resolve().parents[1]
POLL=C.CFUNCTYPE(C.c_int,C.c_void_p)
class Header(C.Structure):
 _fields_=[(n,C.c_uint64) for n in ['estimate','target','poll_blocks','ns','fraction','instructions','wait_advances','hz','ring_pos','ring_count']]+[('ring',C.c_uint64*64),('entries',C.c_uint64),('error',C.c_uint32),('error_detail',C.c_uint32)]
class Entry(C.Structure):
 _fields_=[('pc',C.c_uint64),('size',C.c_uint32),('count',C.c_uint32),('thumb',C.c_uint8),('used',C.c_uint8)]
class Layout(C.Structure):
 _fields_=[('header',Header)]+[(n,C.c_void_p) for n in ['reg','ctl','stop','poll']]+[('cpsr_id',C.c_int),('ctl_code',C.c_uint32),('cache',C.POINTER(Entry))]
assert C.sizeof(Header)==608 and C.sizeof(Entry)==24 and C.sizeof(Layout)==656
class NativeClock(InstructionClock):pass
for _field in ['ns','fraction','instructions','wait_advances','hz']:
 setattr(NativeClock,_field,property(lambda self,n=_field:getattr(self._native_header,n),lambda self,v,n=_field:setattr(self._native_header,n,v)))

class NativeObserver:
 def __init__(self,g):
  self.g=g;self.u=g['u'];self.clock=g['instruction_clock'];self.old_clock_class=type(self.clock)
  if self.old_clock_class is not InstructionClock:raise ValueError('Observer requires the original instruction clock')
  self.lib=C.CDLL(str(ROOT/'work/native_block_observer.dll'))
  self.lib.block_new.argtypes=[C.c_void_p]*4+[C.c_int,C.c_uint32];self.lib.block_new.restype=C.c_void_p
  self.lib.block_seed.argtypes=[C.c_void_p,C.c_uint64,C.c_uint32,C.c_int,C.c_uint32];self.lib.block_seed.restype=C.c_int
  self.lib.block_free.argtypes=[C.c_void_p];self.lib.block_free.restype=None
  self.poll_callback=POLL(self.poll)
  ctl=(uc.UC_CTL_IO_READ_WRITE<<30)|(2<<26)|uc.UC_CTL_TB_REQUEST_CACHE
  self.pointer=self.lib.block_new(C.cast(uclib.uc_reg_read,C.c_void_p),C.cast(uclib.uc_ctl,C.c_void_p),C.cast(uclib.uc_emu_stop,C.c_void_p),C.cast(self.poll_callback,C.c_void_p),UC_ARM_REG_CPSR,ctl)
  if not self.pointer:raise MemoryError('Native observer allocation failed')
  self.header=C.cast(self.pointer,C.POINTER(Header)).contents
  h=self.header;h.estimate=g['kernel_instruction_estimate'];h.target=g.get('kernel_instruction_target',2**63);h.poll_blocks=g['timer_irq_poll_blocks']
  for name in ['ns','fraction','instructions','wait_advances','hz']:setattr(h,name,getattr(self.clock,name))
  for (pc,size,thumb),count in g['kernel_tb_counts'].items():
   if self.lib.block_seed(self.pointer,pc,size,thumb,count):raise ValueError('Existing TB cache exceeds bounded native capacity')
  self.initial_trace=list(g['kernel_blocks']);self.handle=None
 def sync(self,trace=False):
  g=self.g;h=self.header;g['kernel_instruction_estimate']=int(h.estimate);g['timer_irq_poll_blocks']=int(h.poll_blocks)
  if trace:
   count=int(h.ring_count);start=int(h.ring_pos)-count
   rows=self.initial_trace+[dict(pc=hex(h.ring[i%64])) for i in range(start,start+count)]
   g['kernel_blocks'].clear();g['kernel_blocks'].extend(rows[-64:])
  if h.error==1:g['stop_reason_override']='Requested estimated instruction target reached'
  elif h.error:raise RuntimeError('Native host observer error '+str(h.error)+'/'+str(h.error_detail))
 def poll(self,data):
  try:
   self.sync();g=self.g;u=self.u;options=g['options']
   pause=g.get('live_pause_checker')
   if pause is not None and pause():g['stop_reason_override']='Live probe paused by user request';u.emu_stop();return 1
   if time.perf_counter()-g['kernel_wall_started']>options.kernel_time_limit:g['stop_reason_override']='Kernel-stage wall-time safety limit reached';u.emu_stop();return 1
   if g.get('sdcc_idle') is not None:g['sdcc_idle'].poll()
   if options.deliver_timer_irqs:
    bank=g['qcom_timer_banks'][0x0208a000];gic=g['gic_model']
    gic.set_line(17,bank.dgt.poll_irq());gic.set_line(18,bank.gpt.poll_irq());irq=gic.next_irq()
    if irq!=1023 and not u.reg_read(UC_ARM_REG_CPSR)&0x80:
     if len(g['timer_irq_events'])>=options.max_timer_irqs:g['stop_reason_override']='Bounded timer IRQ delivery limit reached';u.emu_stop();return 1
     g['timer_irq_request']=irq;u.emu_stop();return 1
   return 0
  except BaseException as e:
   self.u._hook_exception=RuntimeError('Native observer host callback: '+str(e));self.u.emu_stop();return 1
 def attach(self):
  if self.handle is not None:raise ValueError('Observer already attached')
  handle=C.c_size_t();result=uclib.uc_hook_add(self.u._uch,C.byref(handle),UC_HOOK_BLOCK,C.cast(self.lib.block_callback,C.c_void_p),self.pointer,C.c_uint64(1),C.c_uint64(0))
  if result:raise UcError(result)
  self.handle=handle.value;self.u._callbacks[self.handle]=self.lib.block_callback
  self.clock._native_header=self.header;self.clock.__class__=NativeClock
 def detach(self):
  self.sync(True);values={n:getattr(self.clock,n) for n in ['ns','fraction','instructions','wait_advances','hz']}
  cache=C.cast(self.pointer,C.POINTER(Layout)).contents.cache;restored={}
  for index in range(1<<20):
   entry=cache[index]
   if entry.used:restored[(int(entry.pc),int(entry.size),bool(entry.thumb))]=int(entry.count)
  if len(restored)!=self.header.entries:raise ValueError('Native TB cache export size mismatch')
  self.g['kernel_tb_counts'].clear();self.g['kernel_tb_counts'].update(restored)
  if self.handle is not None:self.u.hook_del(self.handle);self.handle=None
  self.clock.__class__=self.old_clock_class
  for n,v in values.items():setattr(self.clock,n,v)
  del self.clock._native_header
  self.lib.block_free(self.pointer);self.pointer=None
  if self.g.get('native_observer') is self:
   self.u.hook_add(UC_HOOK_BLOCK,self.g['kernel_block']);self.g['native_observer']=None

def held_hook(g,callback=None):
 from legacy_retry_cleanup import cells,SDK_SHA
 import unicorn
 sdk=Path(unicorn.__file__).parent/'unicorn_py3/unicorn.py'
 if unicorn.__version__!='2.1.4' or hashlib.sha256(sdk.read_bytes()).hexdigest()!=SDK_SHA:raise ValueError('Unsupported SDK ABI')
 found=[];target=g['kernel_block'] if callback is None else callback
 for handle,pointer in tuple(g['u']._callbacks.items()):
  for thunk in getattr(pointer,'_objects',{}).values():
   if type(thunk).__name__!='CThunkObject':continue
   for wrapper in gc.get_referents(thunk):
    if not inspect.isfunction(wrapper):continue
    wrapped=getattr(wrapper,'__wrapped__',None)
    if not inspect.isfunction(wrapped):continue
    if cells(wrapper).get('uc') is g['u'] and cells(wrapped).get('callback') is target:found.append(handle)
 if len(found)!=1:raise ValueError('Ambiguous owned block hook')
 return found[0]

def apply_plan(g):
 path=ROOT/'work/live-native-observer-plan.json'
 if not path.exists():return
 p=json.loads(path.read_text())
 if p['expected_estimate']!=g['kernel_instruction_estimate'] or g.get('kernel_debug_events') or g.get('native_observer'):raise ValueError('Native observer checkpoint mismatch')
 install(g,p['dll_sha256'])
 path.rename(path.with_suffix('.applied.json'))

def install(g,dll_sha256,*,restore_stopped=False):
 # A checkpoint may retain a terminal debug event. Reattach bookkeeping only;
 # live_kernel_runtime.resume_kernel still rejects every retained debug stop.
 if g.get('native_observer') or (g.get('kernel_debug_events') and not restore_stopped):raise ValueError('Native observer already installed or guest stopped')
 from live_instruction_target import target_code
 old=g['kernel_block'].__code__;expected=target_code()
 for field in ['co_code','co_consts','co_names','co_varnames','co_freevars','co_cellvars']:
  if getattr(old,field)!=getattr(expected,field):raise ValueError('Held target observer differs from verified source')
 if hashlib.sha256((ROOT/'work/native_block_observer.dll').read_bytes()).hexdigest()!=dll_sha256:raise ValueError('Native observer DLL hash mismatch')
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0
 from armv7_mmu import debug_read
 registers=[UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0,UC_ARM_REG_CPSR]
 def state():
  u=g['u'];clock=g['instruction_clock']
  return ([u.reg_read(r) for r in registers],debug_read(u,u.reg_read(UC_ARM_REG_PC),16),debug_read(u,u.reg_read(UC_ARM_REG_SP)-32,32),[getattr(clock,n) for n in ['ns','fraction','instructions','wait_advances','hz']])
 before=state()
 handle=held_hook(g);observer=NativeObserver(g);observer.attach();g['u'].hook_del(handle);g['native_observer']=observer
 assert state()==before,'Native observer installation changed CPU/stack/clock state'
 g['out']['native_observer']=dict(installed_at=g['kernel_instruction_estimate'],dll_sha256=dll_sha256,installation_cpu_stack_code_clock_unchanged=True,scope='Host observer implementation only; identical TB estimates, shared clock, per-32-block IRQ/pause/watchdog checks; no guest instructions or results skipped')

def entry_code():
 from types import CodeType
 code=compile((ROOT/'work/probe_efi_entry.py').read_text(),'verified probe source','exec')
 found=[c for c in code.co_consts if isinstance(c,CodeType) and c.co_name=='kernel_entry_hook']
 if len(found)!=1:raise ValueError('Ambiguous original kernel entry observer')
 return found[0]

def same_code(a,b):
 from types import CodeType
 for n in ['co_code','co_names','co_varnames','co_freevars','co_cellvars']:
  if getattr(a,n)!=getattr(b,n):return False
 if len(a.co_consts)!=len(b.co_consts):return False
 for x,y in zip(a.co_consts,b.co_consts):
  if isinstance(x,CodeType):
   if not isinstance(y,CodeType) or not same_code(x,y):return False
  elif x!=y:return False
 return True

def apply_entry_retirement(g,path=None):
 path=Path(path) if path is not None else ROOT/'work/live-entry-observer-retirement.json'
 if not path.exists():return
 p=json.loads(path.read_text());callback=g.get('kernel_entry_hook')
 if p['expected_estimate']!=g['kernel_instruction_estimate'] or g.get('kernel_debug_events') or g.get('kernel_entry') is None or not g.get('firmware_exited'):raise ValueError('Entry retirement checkpoint not reached')
 retire_entry(g)
 path.rename(path.with_suffix('.applied.json'))

def retire_entry(g):
 callback=g.get('kernel_entry_hook')
 if g.get('kernel_entry') is None or not g.get('firmware_exited'):raise ValueError('Kernel entry not yet confirmed')
 if callback is None or callback.__globals__ is not g or callback.__closure__ or not same_code(callback.__code__,entry_code()):raise ValueError('Entry observer differs from verified no-op-after-entry source')
 # Its very first condition returns whenever kernel_entry is non-None. Remove
 # only that exact owned block observer, never a guest/device/exception hook.
 handle=held_hook(g,callback);g['u'].hook_del(handle)
 g['out']['entry_observer_retirement']=dict(checkpoint=g['kernel_instruction_estimate'],retired_handle=handle,scope='Only original kernel entry detector; permanent first-condition return after verified entry; no CPU, memory, clock, fault or IRQ behavior change')
