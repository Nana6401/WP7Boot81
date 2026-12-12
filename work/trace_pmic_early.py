"""Exact-source historical replay to find the first PMIC initialization event."""
import sys,os,json,zipfile,hashlib,subprocess,time,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def child(checkpoint):
 sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
 from checkpoint_codec import load_checkpoint,architectural_state,device_fingerprints
 from armv7_mmu import debug_read
 from unicorn import UC_HOOK_BLOCK
 from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_PC,UC_ARM_REG_LR
 from live_kernel_runtime import resume_kernel
 import bugcheck_observer
 g=load_checkpoint(checkpoint);u=g['u'];start=g['kernel_instruction_estimate'];base=0x8574f000;events=[]
 assert not g.get('kernel_debug_events') and bugcheck_observer.active(g) is None
 before=(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),start)
 bugcheck_observer.install(g)
 watch=g['internal_bugcheck_watch'];u.hook_del(watch.hook)
 watch.hook=u.hook_add(UC_HOOK_BLOCK,watch.entry,begin=bugcheck_observer.BASE+bugcheck_observer.ENTRY_RVA,end=bugcheck_observer.BASE+bugcheck_observer.ENTRY_RVA)
 n=g['native_observer'];n.header.target=5250000000;g['kernel_instruction_target']=5250000000
 if n.header.error==1:n.header.error=0;n.header.error_detail=0
 assert before==(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 def read(a,s):
  try:return debug_read(u,a,s).hex()
  except Exception:return None
 def observe(u,address,size,data):
  n.sync(True);regs=[u.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]
  e={'rva':hex(address-base),'count':g['kernel_instruction_estimate'],'registers':[hex(r) for r in regs],'lr':hex(u.reg_read(UC_ARM_REG_LR))}
  if address-base in (0x8e08,0x1259c):e['config']=read(regs[1] if address-base==0x8e08 else regs[0],0x70)
  if address-base==0x8bc0:e['device_handle']=hex(regs[0])
  events.append(e);g['stop_reason_override']='PMIC early initialization trace boundary';u.emu_stop()
 hooks=[u.hook_add(UC_HOOK_BLOCK,observe,begin=base+r,end=base+r) for r in (0x8bc0,0x8e08,0x1259c,0x13bd4,0x1408c,0x1f80)]
 report=ROOT/'outputs/verification'/('pmic-early-'+str(start)+'.json')
 minimum=shutil.disk_usage(ROOT).free
 def publish(result):
  report.write_text(json.dumps({'checkpoint':str(checkpoint),'start':start,'result':result,'events':events,'minimum_free_bytes':minimum,'active_bugcheck':bugcheck_observer.active(g),'guest_debug_events':g.get('kernel_debug_events',[]),'pc':hex(u.reg_read(UC_ARM_REG_PC)),'scope':'Bounded unmodified guest trace; exact historical source baseline; host target raised only'},indent=2))
 while True:
  minimum=min(minimum,shutil.disk_usage(ROOT).free)
  if minimum<9*1024**3:publish({'stop_reason':'Storage guard'});break
  result=resume_kernel(g,128);publish(result)
  print('PMIC_TRACE '+json.dumps({'count':g['kernel_instruction_estimate'],'reason':result['stop_reason'],'report':str(report)}),flush=True)
  if result['stop_reason']!='Bounded kernel instruction probe completed' or g['kernel_instruction_estimate']>=5250000000:break
 for h in hooks:u.hook_del(h)
def main():
 checkpoint=Path(sys.argv[1]).resolve()
 if '--child' in sys.argv:child(checkpoint);return
 if subprocess.run(['powershell','-NoProfile','-Command',"@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -match 'live_probe_worker.py|trace_pmic_early.py.+--child' }).Count"],capture_output=True,text=True).stdout.strip()!='0':raise RuntimeError('Another worker might be active')
 with zipfile.ZipFile(checkpoint) as z:m=json.loads(z.read('manifest.json'))
 changes=[]
 with zipfile.ZipFile(checkpoint.with_suffix('.sources.zip')) as z:
  for name,digest in m['dependencies'].items():
   p=Path(name).resolve();rel=p.relative_to(ROOT).as_posix();original=p.read_bytes()
   if hashlib.sha256(original).hexdigest()!=digest:
    historical=z.read(rel);assert hashlib.sha256(historical).hexdigest()==digest
    changes.append((p,original,historical))
 rollback=ROOT/'work'/('pmic-early-rollback-'+str(time.time_ns())+'.zip')
 with zipfile.ZipFile(rollback,'w',zipfile.ZIP_DEFLATED) as z:
  for p,original,_ in changes:z.writestr(p.relative_to(ROOT).as_posix(),original)
 try:
  for p,_,historical in changes:p.write_bytes(historical)
  result=subprocess.run([sys.executable,str(Path(__file__).resolve()),str(checkpoint),'--child'],cwd=ROOT)
  if result.returncode:raise RuntimeError('Trace child failed '+str(result.returncode))
 finally:
  for p,original,_ in changes:p.write_bytes(original)
  assert all(p.read_bytes()==original for p,original,_ in changes)
  print('PMIC_TRACE sources restored; rollback '+str(rollback),flush=True)
if __name__=='__main__':main()
