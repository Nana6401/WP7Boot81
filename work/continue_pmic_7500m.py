"""Checkpointed offline virtual-PMIC continuation; keeps helper counts separate."""
import sys,json,time,zipfile,hashlib,subprocess,shutil,importlib,runpy,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
START=Path('C:\\Users\\Nana\\Documents\\Codex\\2026-11-11\\ok-th\\outputs\\checkpoints\\pmic-continuation-7250m\\checkpoint-007250735941-1797184266661264800.wpckpt')
CONTROL=ROOT/'work/pmic-7500m-control'
BUNDLE=ROOT/'work/pmic-7500m-source-upgrades.json'
STATUS=ROOT/'outputs/verification/pmic-continuation-7500m-live.json'
FOLDER=ROOT/'outputs/checkpoints/pmic-continuation-7500m'
def child(path):
 sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
 import checkpoint_codec as codec
 from unicorn import UC_HOOK_BLOCK
 from unicorn.arm_const import UC_ARM_REG_PC
 import bugcheck_observer
 from control_files import atomic_json
 g=codec.load_checkpoint(path);u=g['u']
 assert not g.get('kernel_debug_events') and bugcheck_observer.active(g) is None
 assert 7250000000<=g['kernel_instruction_estimate']-g['pmic_helper_instruction_offset']<=7500004096
 if not g.get('ssbi_virtual'):
  assert g['kernel_instruction_estimate']==4948872871 and not g.get('kernel_debug_events') and bugcheck_observer.active(g) is None
  bundle=json.loads(BUNDLE.read_text())
  # Exact historical load precedes explicit, recorded host-model upgrades.
  for name,text in bundle.items():(ROOT/'work'/name).write_text(text,encoding='utf-8',newline='')
  codec=importlib.reload(codec)
  from lcc_i2s_clock import I2sClock
  current=importlib.reload(__import__('qcom_lcc_config')).LccConfig;m=g['lcc_model']
  assert not getattr(m,'i2s_clocks',None)
  before=(codec.architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
  m.i2s_clocks={ns:I2sClock(ns,g['instruction_clock'].now,m.slimbus_clock.audio) for ns in I2sClock.PROFILES}
  m.record['i2s_clocks']={hex(ns):c.record for ns,c in m.i2s_clocks.items()}
  for name in ('read','write'):getattr(type(m),name).__code__=getattr(current,name).__code__
  current_sdc=importlib.reload(__import__('gcc_sdc_apps')).SdcApps
  type(g['gcc_config_model'].sdc_apps).write.__code__=current_sdc.write.__code__
  assert before==(codec.architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
  bugcheck_observer.install(g)
  watch=g['internal_bugcheck_watch'];u.hook_del(watch.hook)
  watch.hook=u.hook_add(UC_HOOK_BLOCK,watch.entry,begin=bugcheck_observer.BASE+bugcheck_observer.ENTRY_RVA,end=bugcheck_observer.BASE+bugcheck_observer.ENTRY_RVA)
  from pmic_virtual_rebind import rebind
  repair=rebind(g)
  g['pmic_helper_instruction_offset']=repair['helper_instructions']
  g['out']['virtual_pmic_rebind']['scope']='Explicit host-assisted virtual-board resource rebind and native driver retry; not natural cold boot or Lumia hardware support'
  print('PMIC_REBIND_COMPLETE '+json.dumps({'helper_instructions':repair['helper_instructions'],'callback':repair['callback']}),flush=True)
 else:codec=importlib.reload(codec)
 if not g.get('virtual_mmio_ram_exclusions'):
  from virtual_mmio_ram_exclusion import apply as exclude_mmio
  correction=exclude_mmio(g)
  g['pmic_helper_instruction_offset']+=correction['helper_instructions']
  print('MMIO_RAM_EXCLUDED '+json.dumps(correction),flush=True)
 runtime=importlib.reload(__import__('live_kernel_runtime'))
 offset=g['pmic_helper_instruction_offset'];target=7500000000+offset
 before_target=(codec.architectural_state(u),codec.device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 native=g['native_observer'];native.header.target=target;g['kernel_instruction_target']=target
 if native.header.error==1:native.header.error=0;native.header.error_detail=0
 assert before_target==(codec.architectural_state(u),codec.device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 state={'state':'ready','pid':__import__('os').getpid(),'target_natural_instructions':7500000000,'helper_instruction_offset':offset,'control':str(CONTROL),'scope':'Virtual donor experiment with explicit PMIC resource rebind; not physical port/full boot'}
 minimum=maximum=current_free=shutil.disk_usage(ROOT).free;last_check=0
 def publish():
  state.update(native_instructions=g['kernel_instruction_estimate'],natural_instructions=g['kernel_instruction_estimate']-offset,pc=hex(u.reg_read(UC_ARM_REG_PC)),stop=g['out'].get('stop_reason'),free_bytes=shutil.disk_usage(ROOT).free,minimum_free_bytes=minimum,maximum_free_bytes=maximum)
  atomic_json(STATUS,state)
 def pause_check():
  nonlocal minimum,maximum,current_free,last_check
  if time.monotonic()-last_check>=2:
   last_check=time.monotonic();current_free=shutil.disk_usage(ROOT).free;minimum=min(minimum,current_free);maximum=max(maximum,current_free)
  return current_free<9*1024**3 or (CONTROL/'pause.request').exists()
 g['live_pause_checker']=pause_check
 def save(reason):
  saved=codec.save_checkpoint(g,FOLDER/f"checkpoint-{g['kernel_instruction_estimate']:012d}-{time.time_ns()}.wpckpt")
  descriptor={**saved,'natural_instructions':g['kernel_instruction_estimate']-offset,'helper_instruction_offset':offset,'reason':reason,'starts_paused':True,'scope':state['scope']}
  atomic_json(FOLDER/'latest.json',descriptor);state['checkpoint']=descriptor;publish();return descriptor
 save('restored-7250m-before-continuation')
 last_save=g['kernel_instruction_estimate'];running=True
 while True:
  if running:
   if g.get('kernel_debug_events') or bugcheck_observer.active(g):running=False;state['state']='fatal'
   elif g['kernel_instruction_estimate']-offset>=7500000000:
    state['state']='target-reached';save('target-7500m');print('PMIC_TARGET_REACHED '+json.dumps(state),flush=True);return
   elif pause_check():running=False;state['state']='paused'
   else:
    state['state']='running';publish();result=runtime.resume_kernel(g,4);publish()
    print('PMIC_CONTINUATION '+json.dumps({'natural':state['natural_instructions'],'native':state['native_instructions'],'pc':state['pc'],'stop':result['stop_reason']}),flush=True)
    if g['kernel_instruction_estimate']-offset>=7500000000 and not g.get('kernel_debug_events') and bugcheck_observer.active(g) is None:
     state['state']='target-reached';save('target-7500m');print('PMIC_TARGET_REACHED '+json.dumps(state),flush=True);return
    if result['stop_reason']!='Bounded kernel instruction probe completed':running=False;state['state']='blocked'
    if g['kernel_instruction_estimate']-last_save>=25000000:
     save('periodic');last_save=g['kernel_instruction_estimate']
   if not running:save(state['state']);print('PMIC_WAITING '+json.dumps(state),flush=True)
  publish()
  for p in sorted((CONTROL/'inbox').glob('*.json')):
   command=json.loads(p.read_text());response={'ok':False}
   try:
    op=command['operation']
    if op=='adapter':
     name=command['module']
     if not re.fullmatch(r'pmic7500_[a-z0-9_]+',name):raise ValueError('Adapter name must be session scoped')
     source=ROOT/'work'/(name+'.py')
     if hashlib.sha256(source.read_bytes()).hexdigest()!=command['sha256']:raise ValueError('Adapter digest mismatch')
     importlib.invalidate_caches();adapter=importlib.reload(sys.modules[name]) if name in sys.modules else importlib.import_module(name)
     response={'ok':True,'result':adapter.apply(g)}
    elif op=='continue':
     if g.get('kernel_debug_events') or bugcheck_observer.active(g):raise ValueError('Guest fatal state; continuation refused')
     if (CONTROL/'pause.request').exists():raise ValueError('Pause request remains')
     running=True;response={'ok':True}
    elif op=='checkpoint':response={'ok':True,'checkpoint':save('explicit')}
    elif op=='close':save('close');response={'ok':True};atomic_json(CONTROL/'responses'/p.name,response);p.unlink();return
    else:raise ValueError('Unsupported local command')
   except Exception as e:response={'ok':False,'error':str(e)}
   atomic_json(CONTROL/'responses'/p.name,response);p.unlink()
  if not running:time.sleep(.2)
def main():
 path=Path(sys.argv[sys.argv.index('--restore')+1]).resolve() if '--restore' in sys.argv else START
 if '--child' in sys.argv:child(path);return
 for d in (CONTROL/'inbox',CONTROL/'responses',FOLDER):d.mkdir(parents=True,exist_ok=True)
 names=['qcom_lcc_config.py','gcc_sdc_apps.py','checkpoint_codec.py','live_kernel_runtime.py']
 BUNDLE.write_text(json.dumps({n:(ROOT/'work'/n).read_bytes().decode('utf-8') for n in names}),encoding='utf-8')
 with zipfile.ZipFile(path) as z:manifest=json.loads(z.read('manifest.json'))
 changes=[]
 with zipfile.ZipFile(path.with_suffix('.sources.zip')) as z:
  for name,digest in manifest['dependencies'].items():
   p=Path(name).resolve();original=p.read_bytes()
   if hashlib.sha256(original).hexdigest()!=digest:
    historical=z.read(p.relative_to(ROOT).as_posix());assert hashlib.sha256(historical).hexdigest()==digest;changes.append((p,original,historical))
 rollback=CONTROL/('source-rollback-'+str(time.time_ns())+'.zip')
 with zipfile.ZipFile(rollback,'w',zipfile.ZIP_DEFLATED) as z:
  for p,original,_ in changes:z.writestr(p.relative_to(ROOT).as_posix(),original)
 try:
  for p,_,historical in changes:p.write_bytes(historical)
  args=[sys.executable,str(Path(__file__).resolve()),'--child','--restore',str(path)]
  r=subprocess.run(args,cwd=ROOT)
  if r.returncode:raise RuntimeError('Continuation worker failed '+str(r.returncode))
 finally:
  for p,original,_ in changes:p.write_bytes(original)
  assert all(p.read_bytes()==original for p,original,_ in changes)
  print('Current source files restored',flush=True)
if __name__=='__main__':main()
