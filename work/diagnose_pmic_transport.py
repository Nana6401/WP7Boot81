"""Run transport setup in a disposable checkpoint clone, never as boot progress."""
import sys,json,zipfile,hashlib,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def child(path):
 sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
 from checkpoint_codec import load_checkpoint
 from armv7_mmu import debug_read,debug_translate
 from unicorn import UC_HOOK_BLOCK
 from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP
 g=load_checkpoint(path);u=g['u'];base=0x8574f000;config=0x82603e18
 assert debug_translate(u,config)==0x4fe03e18
 assert int.from_bytes(debug_read(u,config,4),'little')==1
 stop=u.reg_read(UC_ARM_REG_PC)&~1;events=[]
 def hook(u,address,size,data):
  if len(events)>=128:g['stop_reason_override']='Transport diagnostic budget';u.emu_stop();return
  events.append({'rva':hex(address-base),'registers':[hex(u.reg_read(r)) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)],'lr':hex(u.reg_read(UC_ARM_REG_LR))})
 handles=[u.hook_add(UC_HOOK_BLOCK,hook,begin=base+r,end=base+r) for r in (0x13cec,0x14cd0,0x19ee4,0x19e10,0x214f4,0x21468,0x19d70,0x13d10,0x13d54,0x13d80,0x13bd4,0x13c1c,0x14ec4,0x1a0f4)]
 u.reg_write(UC_ARM_REG_R0,config);u.reg_write(UC_ARM_REG_LR,stop|1)
 g['kernel_wall_started']=time.perf_counter();g['stop_reason_override']=None
 identify='--identify' in sys.argv
 busread='--read' in sys.argv
 if identify or busread:
  sp=u.reg_read(UC_ARM_REG_SP);output=sp-0x20
  u.reg_write(UC_ARM_REG_SP,sp-0x100);u.reg_write(UC_ARM_REG_R0,0)
  u.reg_write(UC_ARM_REG_R1,output);u.reg_write(UC_ARM_REG_R2,output+4)
 if busread:
  u.reg_write(UC_ARM_REG_R1,2);u.reg_write(UC_ARM_REG_R2,output)
  handles.append(u.hook_add(UC_HOOK_BLOCK,hook,begin=base+0x1000,end=base+0x2651d))
 error=None
 try:u.emu_start(base+(0x14ec4 if busread else 0x13bd4 if identify else 0x13cec)+1,stop,timeout=5000000,count=200000)
 except Exception as e:error=str(e)
 out={'checkpoint':str(path),'config':debug_read(u,config,0x70).hex(),'pc':hex(u.reg_read(UC_ARM_REG_PC)),'returned':u.reg_read(UC_ARM_REG_PC)==stop,'return_status':hex(u.reg_read(UC_ARM_REG_R0)),'events':events,'error':error,'host_stop':g.get('stop_reason_override'),'scope':'Disposable cloned CPU with explicit diagnostic function call; not natural boot, no checkpoint promotion or boot instruction credit'}
 if identify or busread:out['identification_output']=debug_read(u,output,8).hex()
 (ROOT/'outputs/verification'/('pmic-busread-diagnostic.json' if busread else 'pmic-identification-diagnostic.json' if identify else 'pmic-transport-diagnostic.json')).write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
def main():
 path=Path(json.loads((ROOT/'outputs/checkpoints/pmic-precall-5250m/latest.json').read_text())['path'])
 if '--child' in sys.argv:child(path);return
 with zipfile.ZipFile(path) as z:m=json.loads(z.read('manifest.json'))
 changes=[]
 with zipfile.ZipFile(path.with_suffix('.sources.zip')) as z:
  for name,h in m['dependencies'].items():
   p=Path(name).resolve();original=p.read_bytes()
   if hashlib.sha256(original).hexdigest()!=h:
    historical=z.read(p.relative_to(ROOT).as_posix());assert hashlib.sha256(historical).hexdigest()==h;changes.append((p,original,historical))
 backup=ROOT/'work'/('pmic-transport-rollback-'+str(time.time_ns())+'.zip')
 with zipfile.ZipFile(backup,'w',zipfile.ZIP_DEFLATED) as z:
  for p,original,_ in changes:z.writestr(p.relative_to(ROOT).as_posix(),original)
 try:
  for p,_,historical in changes:p.write_bytes(historical)
  r=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--child',*[flag for flag in ('--identify','--read') if flag in sys.argv]],cwd=ROOT)
  if r.returncode:raise RuntimeError('Diagnostic failed '+str(r.returncode))
 finally:
  for p,original,_ in changes:p.write_bytes(original)
  assert all(p.read_bytes()==original for p,original,_ in changes)
  print('Current sources restored',flush=True)
if __name__=='__main__':main()
