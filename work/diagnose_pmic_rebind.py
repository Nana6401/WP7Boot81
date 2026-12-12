"""Disposable virtual-board resource rebind and native driver retry experiment."""
import sys,json,time,struct,hashlib,zipfile,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def child(path):
 sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
 from checkpoint_codec import load_checkpoint,architectural_state
 from armv7_mmu import debug_read,debug_translate
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_LR,UC_ARM_REG_SP
 from qcom_ssbi_virtual import install,CONFIG,COMMAND
 import bugcheck_observer
 g=load_checkpoint(path);u=g['u'];base=0x8574f000;config=0x82603e18
 before=architectural_state(u);saved=u.context_save();stop=before['registers']['PC']&~1
 assert bugcheck_observer.active(g) is None
 physical_before={a:hashlib.sha256(u.mem_read(a,4096)).hexdigest() for a in (0x300000,0x500000)}
 m=install(g);calls=[]
 def write(a,data):u.mem_write(debug_translate(u,a),data)
 def word(a):return struct.unpack('<I',debug_read(u,a,4))[0]
 def call(rva,*args):
  u.context_restore(saved);u.reg_write(UC_ARM_REG_SP,before['registers']['SP']-0x100)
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
    u.emu_start(pc,stop,timeout=5000000,count=1000000)
    g['native_observer'].sync(True)
    if u.reg_read(UC_ARM_REG_PC)==stop or g.get('stop_reason_override'):break
    pc=u.reg_read(UC_ARM_REG_PC)|int(bool(u.reg_read(UC_ARM_REG_CPSR)&32))
    print('PMIC_HELPER '+json.dumps({'rva':hex(rva),'slice':part+1,'pc':hex(pc),'transactions':m.record['transactions']}),flush=True)
  except Exception as e:error=str(e)
  g['native_observer'].sync(True)
  item={'rva':hex(rva),'args':[hex(a) for a in args],'pc':hex(u.reg_read(UC_ARM_REG_PC)),'status':hex(u.reg_read(UC_ARM_REG_R0)),'error':error,'host_stop':g.get('stop_reason_override')};calls.append(item)
  if error or u.reg_read(UC_ARM_REG_PC)!=stop:raise RuntimeError('Native helper did not return: '+json.dumps(item))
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
 out={'checkpoint':str(path),'calls':calls,'error':error,'callback':hex(word(base+0x3bfec)),'discovered':debug_read(u,base+0x3ae90,0x1c).hex(),'config':debug_read(u,config,0x70).hex(),'cpu_registers_restored':architectural_state(u)==before,'old_ram_pages_unchanged':physical_before==physical_after,'ssbi':m.record,'scope':'Disposable virtual-board rebind experiment; explicit resource/config retry, native guest teardown/initialization, not natural boot or phone compatibility'}
 (ROOT/'outputs/verification/pmic-rebind-diagnostic.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
def main():
 path=Path(json.loads((ROOT/'outputs/checkpoints/pmic-precall-5250m/latest.json').read_text())['path'])
 if '--child' in sys.argv:child(path);return
 with zipfile.ZipFile(path) as z:m=json.loads(z.read('manifest.json'))
 changes=[]
 with zipfile.ZipFile(path.with_suffix('.sources.zip')) as z:
  for name,h in m['dependencies'].items():
   p=Path(name);original=p.read_bytes()
   if hashlib.sha256(original).hexdigest()!=h:
    historical=z.read(p.relative_to(ROOT).as_posix());assert hashlib.sha256(historical).hexdigest()==h;changes.append((p,original,historical))
 rollback=ROOT/'work'/('pmic-rebind-rollback-'+str(time.time_ns())+'.zip')
 with zipfile.ZipFile(rollback,'w',zipfile.ZIP_DEFLATED) as z:
  for p,original,_ in changes:z.writestr(p.relative_to(ROOT).as_posix(),original)
 try:
  for p,_,historical in changes:p.write_bytes(historical)
  r=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--child'],cwd=ROOT)
  if r.returncode:raise RuntimeError('Rebind experiment failed '+str(r.returncode))
 finally:
  for p,original,_ in changes:p.write_bytes(original)
  assert all(p.read_bytes()==original for p,original,_ in changes)
  print('Current sources restored',flush=True)
if __name__=='__main__':main()
