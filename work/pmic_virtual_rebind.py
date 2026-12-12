"""Explicit host-assisted virtual PMIC resource rebind; guest code remains original."""
import sys,json,time,struct,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def rebind(g):
 from checkpoint_codec import architectural_state
 from armv7_mmu import debug_read,debug_translate
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_LR,UC_ARM_REG_SP
 from qcom_ssbi_virtual import install,CONFIG,COMMAND
 import bugcheck_observer
 u=g['u'];base=0x8574f000;config=0x82603e18;start=g['kernel_instruction_estimate']
 before=architectural_state(u);saved=u.context_save();stop=before['registers']['PC']&~1
 assert bugcheck_observer.active(g) is None
 physical_before={a:hashlib.sha256(u.mem_read(a,4096)).hexdigest() for a in (0x300000,0x500000)}
 m=install(g);calls=[]
 def write(a,data):u.mem_write(debug_translate(u,a),data)
 def word(a):return struct.unpack('<I',debug_read(u,a,4))[0]
 def call(rva,*args):
  u.context_restore(saved);u.reg_write(UC_ARM_REG_SP,before['registers']['SP']-0x100)
  from unicorn import UC_HOOK_BLOCK
  call_sp=u.reg_read(UC_ARM_REG_SP);returned=[False]
  def returned_to_caller(cpu,address,size,data):
   if cpu.reg_read(UC_ARM_REG_SP)==call_sp:returned[0]=True;cpu.emu_stop()
  return_hook=u.hook_add(UC_HOOK_BLOCK,returned_to_caller,begin=stop,end=stop)
  for r,v in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),args):u.reg_write(r,v)
  u.reg_write(UC_ARM_REG_LR,stop|1);g['kernel_wall_started']=time.perf_counter();g['stop_reason_override']=None
  error=None
  try:
   from unicorn.arm_const import UC_ARM_REG_CPSR
   pc=base+rva+1
   for part in range(64):
    if g.get('timer_irq_request') is not None:
     from arm_irq_entry import enter_irq
     irq=g['timer_irq_request'];g['timer_irq_request']=None;event=enter_irq(u)
     if event is None:raise RuntimeError('Diagnostic IRQ became masked')
     event['irq']=irq;g['timer_irq_events'].append(event);g['irq_resume_count']+=1
     pc=u.reg_read(UC_ARM_REG_PC)|int(bool(u.reg_read(UC_ARM_REG_CPSR)&32))
    g['kernel_wall_started']=time.perf_counter()
    u.emu_start(pc,0xffffffff,timeout=5000000,count=1000000)
    g['native_observer'].sync(True)
    if returned[0] or g.get('stop_reason_override'):break
    pc=u.reg_read(UC_ARM_REG_PC)|int(bool(u.reg_read(UC_ARM_REG_CPSR)&32))
    print('PMIC_HELPER '+json.dumps({'rva':hex(rva),'slice':part+1,'pc':hex(pc),'transactions':m.record['transactions']}),flush=True)
  except Exception as e:error=str(e)
  u.hook_del(return_hook)
  g['native_observer'].sync(True)
  item={'rva':hex(rva),'args':[hex(a) for a in args],'pc':hex(u.reg_read(UC_ARM_REG_PC)),'status':hex(u.reg_read(UC_ARM_REG_R0)),'error':error,'host_stop':g.get('stop_reason_override')};calls.append(item)
  if error or not returned[0] or u.reg_read(UC_ARM_REG_PC)!=stop:raise RuntimeError('Native helper did not return: '+json.dumps(item))
  return u.reg_read(UC_ARM_REG_R0)
 error=None
 try:
  bus=word(base+0x3ad00);assert bus==0x82602110
  assert call(0x215e8,bus)==0 # Native MmUnmapIoSpace path; no physical page edits.
  assert call(0x19e9c,bus)==0 # Native bus handle teardown.
  write(config+4,struct.pack('<I',CONFIG));write(config+0xc,struct.pack('<I',COMMAND))
  write(config+0x14,b'\0') # Retry the original one-time initializer after rebinding.
  status=call(0x1259c,config)
  if status!=0:raise RuntimeError('Native PMIC initializer returned '+hex(status))
 except Exception as e:error=str(e)
 finally:u.context_restore(saved)
 physical_after={a:hashlib.sha256(u.mem_read(a,4096)).hexdigest() for a in physical_before}
 out={'helper_instructions':g['kernel_instruction_estimate']-start,'calls':calls,'error':error,'callback':hex(word(base+0x3bfec)),'discovered':debug_read(u,base+0x3ae90,0x1c).hex(),'config':debug_read(u,config,0x70).hex(),'cpu_registers_restored':architectural_state(u)==before,'old_ram_pages_unchanged':physical_before==physical_after,'ssbi':m.record,'scope':'Disposable virtual-board rebind experiment; explicit resource/config retry, native guest teardown/initialization, not natural boot or phone compatibility'}
 if error:raise RuntimeError(json.dumps(out))
 assert out['cpu_registers_restored'] and out['old_ram_pages_unchanged'] and out['callback']=='0x85765ff5'
 g['out']['virtual_pmic_rebind']=out
 return out
