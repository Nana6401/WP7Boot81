"""Remove a conflicting virtual peripheral page through the native guest API."""
import struct,time,json
def apply(g):
 from checkpoint_codec import architectural_state
 from armv7_mmu import debug_read,debug_translate
 from unicorn import UC_HOOK_BLOCK
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR
 import bugcheck_observer
 u=g['u'];before=architectural_state(u);saved=u.context_save();stop=before['registers']['PC']&~1;sp=before['registers']['SP']-0x100
 assert bugcheck_observer.active(g) is None and not g.get('kernel_debug_events')
 # Known kernel build already signature/hash-checked by the bugcheck observer.
 block_pointer=0x80c15000+2315572
 def ranges():
  ptr=struct.unpack('<I',debug_read(u,block_pointer,4))[0];n,pages=struct.unpack('<II',debug_read(u,ptr,8))
  if not 0<n<=128:raise ValueError('Invalid physical RAM run count')
  raw=debug_read(u,ptr+8,n*8)
  return {'pages':pages,'runs':[list(struct.unpack_from('<II',raw,i*8)) for i in range(n)]}
 before_runs=ranges();physical=0x02011000;size=4096
 assert any(a<=physical//4096<a+n for a,n in before_runs['runs'])
 assert (physical,physical+4096) in u._checkpoint_mmio
 a=before['registers']['SP']-0x20
 for address,data in [(a,struct.pack('<Q',physical)),(a+8,struct.pack('<Q',size))]:u.mem_write(debug_translate(u,address),data)
 u.reg_write(UC_ARM_REG_SP,sp);u.reg_write(UC_ARM_REG_R0,a);u.reg_write(UC_ARM_REG_R1,a+8);u.reg_write(UC_ARM_REG_LR,stop|1)
 returned=[False]
 def hit(cpu,address,length,data):
  if cpu.reg_read(UC_ARM_REG_SP)==sp:returned[0]=True;cpu.emu_stop()
 hook=u.hook_add(UC_HOOK_BLOCK,hit,begin=stop,end=stop);start=g['kernel_instruction_estimate'];status=None
 try:
  pc=0x81028ded;g['stop_reason_override']=None
  for _ in range(32):
   if g.get('timer_irq_request') is not None:
    from arm_irq_entry import enter_irq
    irq=g['timer_irq_request'];g['timer_irq_request']=None;event=enter_irq(u)
    if event is None:raise RuntimeError('Memory exclusion IRQ became masked')
    event['irq']=irq;g['timer_irq_events'].append(event);g['irq_resume_count']+=1
    pc=u.reg_read(UC_ARM_REG_PC)|int(bool(u.reg_read(UC_ARM_REG_CPSR)&32))
   g['kernel_wall_started']=time.perf_counter();u.emu_start(pc,0xffffffff,timeout=5000000,count=1000000);g['native_observer'].sync(True)
   if returned[0] or g.get('stop_reason_override'):break
   pc=u.reg_read(UC_ARM_REG_PC)|int(bool(u.reg_read(UC_ARM_REG_CPSR)&32))
  if not returned[0]:raise RuntimeError('Memory exclusion did not return')
  status=u.reg_read(UC_ARM_REG_R0)
  if status:raise RuntimeError('Native memory removal failed: '+hex(status))
 finally:u.hook_del(hook);u.context_restore(saved)
 after_runs=ranges()
 assert not any(a<=physical//4096<a+n for a,n in after_runs['runs']),after_runs
 assert after_runs['pages']==before_runs['pages']-1
 assert architectural_state(u)==before
 result={'physical_start':hex(physical),'bytes':size,'native_api':'MmRemovePhysicalMemory','native_status':hex(status),'before':before_runs,'after':after_runs,'helper_instructions':g['kernel_instruction_estimate']-start,'cpu_registers_restored':True,'scope':'Native guest memory-manager update; no direct PFN/PTE edits; explicit assisted virtual-board correction'}
 g['virtual_mmio_ram_exclusions']=result;g['out']['virtual_mmio_ram_exclusions']=result
 return result
