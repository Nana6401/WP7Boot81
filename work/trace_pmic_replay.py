"""Bounded PMIC replay using exact historical sources, restored transactionally."""
import sys,json,hashlib,zipfile,subprocess,time,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CHECKPOINT=ROOT/'outputs/checkpoints/checkpoint-004948872871-1797088552935207700.wpckpt'

def child():
 sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
 from checkpoint_codec import load_checkpoint,architectural_state,device_fingerprints,save_checkpoint
 from armv7_mmu import debug_read
 from unicorn import UC_HOOK_CODE
 from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_LR
 from live_kernel_runtime import resume_kernel
 import bugcheck_observer
 g=load_checkpoint(CHECKPOINT);u=g['u'];base=0x8574f000;events=[]
 assert g['kernel_instruction_estimate']==4948872871
 assert bugcheck_observer.active(g) is None and not g.get('kernel_debug_events')
 before=(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 bugcheck_observer.install(g)
 assert before==(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 # Reapply the already-tested I2S backend at its original boundary. Historical
 # checkpoint dependencies were validated before this explicit host upgrade.
 from lcc_i2s_clock import I2sClock
 m=g['lcc_model'];assert not getattr(m,'i2s_clocks',None)
 adapter=runpy.run_path(str(ROOT/'work/pmic-replay-lcc-adapter.py'))['LccConfig']
 m.i2s_clocks={ns:I2sClock(ns,g['instruction_clock'].now,m.slimbus_clock.audio) for ns in I2sClock.PROFILES}
 m.record['i2s_clocks']={hex(ns):c.record for ns,c in m.i2s_clocks.items()}
 type(m).read.__code__=adapter.read.__code__;type(m).write.__code__=adapter.write.__code__
 assert before[0]==architectural_state(u) and before[2:]==(g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 def read(address,size):
  try:return debug_read(u,address,size).hex()
  except Exception as e:return {'unreadable':str(e)}
 def observe(u,address,size,data):
  r=[u.reg_read(x) for x in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]
  event={'rva':hex(address-base),'registers':[hex(x) for x in r],'lr':hex(u.reg_read(UC_ARM_REG_LR)),'count':g['kernel_instruction_estimate']}
  if address-base in (0x8e08,0x1259c):event['config']=read(r[1] if address-base==0x8e08 else r[0],0x70)
  if address-base==0x1ff4:
   event['table']=read(base+0x3bfe0,0x1e8);event['detected']=read(base+0x3ae90,0x1c)
   if not r[3]:g['stop_reason_override']='PMIC diagnostic: stopped before NULL callback';u.emu_stop()
  events.append(event)
  if len(events)>128:raise RuntimeError('PMIC diagnostic event budget exceeded')
 handles=[u.hook_add(UC_HOOK_CODE,observe,begin=base+r,end=base+r) for r in (0x8e08,0x1259c,0x13bd4,0x13c1c,0x127c0,0x1408c,0x1ff4)]
 result=resume_kernel(g,1)
 for h in handles:u.hook_del(h)
 assert result['end_estimate']==4948953243 and result['stop_reason']=='PMIC diagnostic: stopped before NULL callback'
 assert bugcheck_observer.active(g) is None and not g.get('kernel_debug_events')
 # Record the explicitly upgraded class source before exporting the branch.
 (ROOT/'work/qcom_lcc_config.py').write_bytes((ROOT/'work/pmic-replay-lcc-adapter.py').read_bytes())
 saved=save_checkpoint(g,ROOT/'outputs/checkpoints/pmic-precall-5250m'/('checkpoint-'+str(time.time_ns())+'.wpckpt'))
 # This diagnostic branch is not selected by the primary latest.json.
 out={'checkpoint':str(CHECKPOINT),'saved_checkpoint':saved,'result':result,'events':events,'active_bugcheck':bugcheck_observer.active(g),'guest_debug_events':g.get('kernel_debug_events',[]),'scope':'Bounded native guest replay; host observation only, no guest patches'}
 Path(ROOT/'outputs/verification/pmic-replay-5250m.json').write_text(json.dumps(out,indent=2))
 print(json.dumps(out,indent=2))

def main():
 if '--child' in sys.argv:child();return
 if '--verify' in sys.argv:
  sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
  from checkpoint_codec import load_checkpoint,architectural_state
  import bugcheck_observer
  from unicorn.arm_const import UC_ARM_REG_PC
  saved=json.loads((ROOT/'outputs/verification/pmic-replay-5250m.json').read_text())['saved_checkpoint']
  g=load_checkpoint(saved['path']);assert g['kernel_instruction_estimate']==4948953243 and g['u'].reg_read(UC_ARM_REG_PC)==0x85750ff4
  assert not g.get('kernel_debug_events') and bugcheck_observer.active(g) is None
  assert g['internal_bugcheck_watch'] and len(g['lcc_model'].i2s_clocks)==5
  (ROOT/'outputs/verification/pmic-precall-restore-5250m.json').write_text(json.dumps({'passed':True,'checkpoint':saved,'count':g['kernel_instruction_estimate'],'pc':hex(g['u'].reg_read(UC_ARM_REG_PC)),'guest_execution':False,'scope':'Fresh-process exact-source checkpoint restore; CPU/device references validated by loader'},indent=2))
  print('PASS: fresh-process pre-call checkpoint restore; no guest execution');return
 with zipfile.ZipFile(CHECKPOINT) as z:manifest=json.loads(z.read('manifest.json'))
 changes=[]
 with zipfile.ZipFile(CHECKPOINT.with_suffix('.sources.zip')) as z:
  for name,digest in manifest['dependencies'].items():
   path=Path(name).resolve();rel=path.relative_to(ROOT).as_posix()
   if ROOT/'work' not in path.parents:raise ValueError('Dependency outside project source')
   original=path.read_bytes()
   if hashlib.sha256(original).hexdigest()!=digest:
    historical=z.read(rel)
    assert hashlib.sha256(historical).hexdigest()==digest
    changes.append((path,original,historical))
 backup=ROOT/'work'/('pmic-replay-source-rollback-'+str(time.time_ns())+'.zip')
 (ROOT/'work/pmic-replay-lcc-adapter.py').write_bytes((ROOT/'work/qcom_lcc_config.py').read_bytes())
 with zipfile.ZipFile(backup,'w',zipfile.ZIP_DEFLATED) as z:
  for path,original,_ in changes:z.writestr(path.relative_to(ROOT).as_posix(),original)
 try:
  for path,_,historical in changes:path.write_bytes(historical)
  completed=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--child'],cwd=ROOT)
  if completed.returncode:raise RuntimeError('Historical diagnostic child failed: '+str(completed.returncode))
  completed=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--verify'],cwd=ROOT)
  if completed.returncode:raise RuntimeError('Fresh-process verification failed: '+str(completed.returncode))
 finally:
  for path,original,_ in changes:path.write_bytes(original)
  for path,original,_ in changes:assert path.read_bytes()==original
  print('Current source restored; rollback archive:',backup,flush=True)
if __name__=='__main__':main()
