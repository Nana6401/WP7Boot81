"""Host handling of one verified donor WFI, using existing virtual timers only."""
import json,time
from pathlib import Path
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_CPSR

class WfiWait:
 def __init__(self,g):
  from armv7_mmu import debug_read
  self.g=g;self.pc=g['hal_base']+0x9c9e;self.seen=False;self.waiting=False
  self.signature=bytes.fromhex('bff34f8f30bfbde80088')
  if debug_read(g['u'],self.pc-4,10)!=self.signature:raise ValueError('Donor WFI context mismatch')
  self.record=dict(site=hex(self.pc),scope='Verified native WFI; advance shared virtual time to existing timer match, no fabricated IRQ or guest code change',events=[],attempt_count=0,wake_count=0,timed_wake_count=0,idle_nanoseconds=0,events_retained_limit=128)
  self.hook=g['u'].hook_add(UC_HOOK_CODE,self.observe,begin=self.pc,end=self.pc)
 def observe(self,u,address,size,data):
  from armv7_mmu import debug_read
  cpsr=u.reg_read(UC_ARM_REG_CPSR)
  site=getattr(self,'additional_sites',{}).get(address)
  if site is None:
   valid=address==self.pc and debug_read(u,self.pc-4,10)==self.signature
  else:
   first,signature=site
   valid=debug_read(u,first,len(signature))==signature
  if size!=2 or not cpsr&32 or cpsr&((0x3f<<10)|(3<<25)) or not valid:
   raise RuntimeError('Unsupported WFI execution context')
  self.active_pc=address;self.seen=True
 def begin_slice(self):self.seen=False
 def after_slice(self):
  g=self.g;u=g['u']
  if not (self.seen or self.waiting) or g.get('stop_reason_override'):return False
  self.seen=False
  self.waiting=True
  pc=getattr(self,'active_pc',self.pc)
  if u.reg_read(UC_ARM_REG_PC)!=pc+2:raise RuntimeError('WFI did not return at its native successor')
  events=self.record['events']
  clock=g['instruction_clock'];bank=g['qcom_timer_banks'][0x0208a000];gic=g['gic_model'];start=clock.now()
  event=dict(start_ns=start,successor=hex(pc+2),cpsr=hex(u.reg_read(UC_ARM_REG_CPSR)),woke=False)
  events.append(event)
  self.record['attempt_count']+=1
  if len(events)>128:del events[:-128]
  for _ in range(2048):
   pause=g.get('live_pause_checker')
   if pause is not None and pause():
    g['stop_reason_override']='Live probe paused by user request';return False
   if time.perf_counter()-g['kernel_wall_started']>g['options'].kernel_time_limit:
    g['stop_reason_override']='Kernel-stage wall-time safety limit reached';return False
   if g.get('sdcc_idle') is not None:g['sdcc_idle'].poll()
   gic.set_line(17,bank.dgt.poll_irq());gic.set_line(18,bank.gpt.poll_irq())
   irq=gic.next_irq()
   if irq!=1023:
    self.waiting=False
    event.update(end_ns=clock.now(),elapsed_ns=clock.now()-start,woke=True,irq=irq)
    self.record['wake_count']+=1;self.record['timed_wake_count']+=int(clock.now()>start)
    # A masked IRQ can wake WFI. Native code must unmask before exception entry.
    if not u.reg_read(UC_ARM_REG_CPSR)&0x80:
     if len(g['timer_irq_events'])>=g['options'].max_timer_irqs:raise RuntimeError('Bounded timer IRQ delivery limit reached')
     g['timer_irq_request']=irq
    return True
   delays=[]
   for timer in (bank.gpt,bank.dgt):
    if not timer.enable&1:continue
    total=timer.total();period=timer.match+1 if timer.enable&2 else 1<<32
    target=timer.match+((total-timer.match)//period+1)*period
    deadline=timer.epoch+((target-timer.value)*1000000000+timer.hz-1)//timer.hz
    delays.append(max(1,deadline-clock.now()))
   if not delays:raise RuntimeError('WFI has no enabled modeled timer wake source')
   delta=min(1000000,min(delays))
   if clock.now()+delta-start>1000000000:raise RuntimeError('WFI has no deliverable wake within one virtual second')
   clock.advance_wait(delta)
   self.record['idle_nanoseconds']+=delta;event.update(end_ns=clock.now(),elapsed_ns=clock.now()-start)
  raise RuntimeError('Bounded WFI wait iteration limit reached')

def apply_plan(g):
 path=Path(__file__).resolve().parent/'live-wfi-plan.json'
 if not path.exists():return
 plan=json.loads(path.read_text())
 if g['kernel_instruction_estimate']!=plan['expected_estimate'] or g['kernel_debug_events']:raise ValueError('WFI plan checkpoint mismatch')
 if g.get('wfi_wait') is not None:raise ValueError('WFI observer already installed')
 if not g['options'].instruction_clock or not g['options'].deliver_timer_irqs or g.get('instruction_clock') is None or g.get('gic_model') is None:raise ValueError('WFI requires existing shared clock and IRQ models')
 model=WfiWait(g);g['wfi_wait']=model;g['out']['wfi_wait']=model.record
 path.rename(path.with_name('live-wfi-plan.applied.json'))

def apply_history_plan(g,path=None):
 path=Path(path) if path is not None else Path(__file__).resolve().parent/'live-wfi-history-plan.json'
 if not path.exists():return
 plan=json.loads(path.read_text());m=g.get('wfi_wait')
 if g['kernel_instruction_estimate']!=plan['expected_estimate'] or g.get('kernel_debug_events') or m is None or not m.waiting:raise ValueError('WFI history plan checkpoint mismatch')
 if g['out']['stop_reason']!='Kernel probe: Bounded WFI wake observation limit reached' or len(m.record['events'])!=1024 or not all(e.get('woke') for e in m.record['events']):raise ValueError('Not the reviewed completed WFI diagnostic bound')
 import inspect
 old=type(m).after_slice;new=WfiWait.after_slice
 if old.__globals__ is not globals() or old.__closure__ or new.__closure__ or inspect.signature(old)!=inspect.signature(new):raise ValueError('WFI observer hot-update ABI mismatch')
 old.__code__=new.__code__;old.__defaults__=new.__defaults__
 events=m.record['events'];m.record.update(attempt_count=len(events),wake_count=len(events),timed_wake_count=sum(e['elapsed_ns']>0 for e in events),idle_nanoseconds=sum(e['elapsed_ns'] for e in events),events_retained_limit=128)
 del events[:-128]
 path.rename(path.with_name('live-wfi-history-plan.applied.json'))
