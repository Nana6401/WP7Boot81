import sys,json,subprocess,tempfile,hashlib,types,collections,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
from unicorn import *
from unicorn.arm_const import *
from checkpoint_engine import enable_tracking
from checkpoint_codec import save_checkpoint,load_checkpoint
from checkpoint_test_models import Device
from instruction_clock import InstructionClock

def describe(g):
 u=g['u'];return dict(count=g['kernel_instruction_estimate'],registers=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_D0]],ram_sha256=hashlib.sha256(bytes(u.mem_read(0x10000,8192))).hexdigest(),ns=g['instruction_clock'].now(),reads=g['device'].reads,value=g['device'].value,root_shared=g['device'].root is g,clock_shared=g['device'].clock is g['instruction_clock'],globals_shared=g['kernel_block'].__globals__ is g)
def fixture():
 enable_tracking();u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,8192);u.mem_write(0x10000,bytes.fromhex('116801301860fbe7'))
 clock=InstructionClock();device=Device(clock)
 g=dict(__name__='checkpoint_dynamic_fixture',__file__=__file__,__builtins__=__builtins__,u=u,instruction_clock=clock,device=device,kernel_instruction_estimate=0,kernel_tb_counts={},native_observer=None,live_pause_checker=None,out={})
 device.root=g
 exec("def kernel_block(u,address,size,data):\n global kernel_instruction_estimate\n tb=u.ctl_request_cache(address)\n count=tb[1] if tb[0]==address and tb[2]==size else size//2\n kernel_instruction_estimate+=count\n instruction_clock.advance_instructions(count)\n",g)
 u.hook_add(UC_HOOK_BLOCK,g['kernel_block']);u.mmio_map(0x90000,4096,device.read,None,device.write,None)
 u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_R2,0x90000);u.reg_write(UC_ARM_REG_R3,0x11000);u.reg_write(UC_ARM_REG_SP,0x11f00);u.reg_write(UC_ARM_REG_D0,0x1122334455667788)
 return g

if len(sys.argv)>1:
 mode,path,result=sys.argv[1:]
 if mode=='save':
  g=fixture();g['u'].emu_start(0x10001,0x10800,count=1000);before=describe(g);save_checkpoint(g,path);assert before==describe(g)
  g['u'].emu_start(g['u'].reg_read(UC_ARM_REG_PC)|1,0x10800,count=1000);after=describe(g)
  Path(result).write_text(json.dumps(dict(before=before,after=after)))
 elif mode=='restore':
  g=load_checkpoint(path);before=describe(g);g['u'].emu_start(g['u'].reg_read(UC_ARM_REG_PC)|1,0x10800,count=1000);Path(result).write_text(json.dumps(dict(before=before,after=describe(g))))
 else:raise ValueError(mode)
else:
 with tempfile.TemporaryDirectory(dir=ROOT/'work',prefix='checkpoint-process-test-') as folder:
  folder=Path(folder);checkpoint=folder/'saved.wpckpt';expected=folder/'expected.json';actual=folder/'actual.json'
  for args in [('save',checkpoint,expected),('restore',checkpoint,actual)]:
   p=subprocess.run([sys.executable,__file__,*[str(a) for a in args]],cwd=ROOT,capture_output=True,text=True)
   if p.returncode:raise RuntimeError(p.stdout+p.stderr)
  assert json.loads(expected.read_text())==json.loads(actual.read_text())
  companion=checkpoint.with_suffix('.sources.zip');assert companion.is_file()
  with zipfile.ZipFile(checkpoint) as saved,zipfile.ZipFile(companion) as sources:
   manifest=json.loads(saved.read('manifest.json'))
   for name,digest in manifest['dependencies'].items():
    relative=Path(name).relative_to(Path.cwd()).as_posix()
    assert hashlib.sha256(sources.read(relative)).hexdigest()==digest
  corrupt=folder/'corrupt.wpckpt'
  with zipfile.ZipFile(checkpoint) as original,zipfile.ZipFile(corrupt,'w') as changed:
   for name in original.namelist():
    data=original.read(name)
    if name=='state.pkl':data=bytes([data[0]^1])+data[1:]
    changed.writestr(name,data)
  rejected=subprocess.run([sys.executable,__file__,'restore',str(corrupt),str(actual)],cwd=ROOT,capture_output=True,text=True)
  assert rejected.returncode!=0 and 'Python-state integrity mismatch' in rejected.stderr
  print('PASS: producer process exited; fresh process restored CPU/VFP, RAM, clock, MMIO state, shared globals and resumed identically')
