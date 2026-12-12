"""Cross-process MMU, banked stack and NEON guest-fault continuation controls."""
import ast,sys,json,tempfile,subprocess,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
from checkpoint_engine import enable_tracking
from checkpoint_codec import save_checkpoint,load_checkpoint,architectural_state
from instruction_clock import InstructionClock
from unicorn import UC_HOOK_INTR,UC_HOOK_BLOCK
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R3,UC_ARM_REG_SP,UC_ARM_REG_CPSR
from armv7_mmu import debug_read
from arm_data_abort import enter_translation_abort

def fixture(level,thumb):
 enable_tracking()
 source=ROOT/'work/test_cross_page_neon_store.py';tree=ast.parse(source.read_text());nodes=[]
 for node in tree.body:
  if isinstance(node,ast.For):break
  nodes.append(node)
 ns={'__file__':str(source)};old_argv=sys.argv;sys.argv=[str(source)]
 try:exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),'exec'),ns)
 finally:sys.argv=old_argv
 u,first,boundary,repair,value=ns['cpu'](level,0xffe,thumb)
 g=dict(__name__='checkpoint_mmu_fixture',__file__=__file__,__builtins__=__builtins__,u=u,instruction_clock=InstructionClock(),kernel_instruction_estimate=0,kernel_tb_counts={},native_observer=None,live_pause_checker=None,out={},first=first,debug_read=debug_read,enter_translation_abort=enter_translation_abort,events=[])
 exec('def kernel_block(u,address,size,data):\n global kernel_instruction_estimate\n kernel_instruction_estimate+=1\n instruction_clock.advance_instructions(1)\ndef fault(u,number,data):\n event=enter_translation_abort(u,number)\n assert event is not None\n events.append(event)\n',g)
 u.hook_add(UC_HOOK_INTR,g['fault']);u.hook_add(UC_HOOK_BLOCK,g['kernel_block']);u.reg_write(UC_ARM_REG_PC,0x10001)
 return g

def run(g):
 u=g['u'];u.emu_start(u.reg_read(UC_ARM_REG_PC)|1,0x10800,count=100)
 assert len(g['events'])==1 and debug_read(u,g['first']+0xffe,32)==bytes(range(32))
 assert u.reg_read(UC_ARM_REG_R3)==g['first']+0xffe+32 and u.reg_read(UC_ARM_REG_SP)==0x50000
 cpsr=u.reg_read(UC_ARM_REG_CPSR);u.reg_write(UC_ARM_REG_CPSR,0x17);abort_sp=u.reg_read(UC_ARM_REG_SP);u.reg_write(UC_ARM_REG_CPSR,cpsr)
 assert abort_sp==0x51000
 return dict(cpu=architectural_state(u),events=g['events'],count=g['kernel_instruction_estimate'],ns=g['instruction_clock'].now(),abort_sp=abort_sp,payload=debug_read(u,g['first']+0xffe,32).hex())

if __name__=='__main__':
 if len(sys.argv)>1:
  mode,path,result,level,thumb=sys.argv[1:]
  if mode=='save':g=fixture(int(level),bool(int(thumb)));save_checkpoint(g,path)
  else:g=load_checkpoint(path)
  Path(result).write_text(json.dumps(run(g),sort_keys=True))
 else:
  with tempfile.TemporaryDirectory(dir=ROOT/'work',prefix='checkpoint-mmu-test-') as directory:
   folder=Path(directory)
   for level in [1,2]:
    for thumb in [0,1]:
     for mode in ['save','restore']:
      result=subprocess.run([sys.executable,__file__,mode,str(folder/'cpu.wpckpt'),str(folder/(mode+'.json')),str(level),str(thumb)],capture_output=True,text=True,cwd=ROOT)
      assert result.returncode==0,result.stdout+result.stderr
     assert (folder/'save.json').read_text()==(folder/'restore.json').read_text()
     (folder/'cpu.wpckpt').unlink()
  print('PASS: four fresh-process MMU/NEON fault continuations, guest PTE repair and banked abort stacks match')
