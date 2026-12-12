import sys,json,tempfile,collections,time
from types import FunctionType
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from native_block_observer import entry_code,apply_entry_retirement
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('0130fde7'))
g=dict(u=u,kernel_entry={'verified':True},firmware_exited=True,kernel_instruction_estimate=0,kernel_debug_events=[],out={})
g['kernel_entry_hook']=FunctionType(entry_code(),g,'kernel_entry_hook');u.hook_add(UC_HOOK_BLOCK,g['kernel_entry_hook'])
before=bytes(u.mem_read(0x10000,4096));regs=[u.reg_read(x) for x in [UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_CPSR]]
with tempfile.TemporaryDirectory(dir='work',prefix='entry-retirement-test-') as folder:
 path=Path(folder)/'plan.json';path.write_text(json.dumps({'expected_estimate':0}))
 g['kernel_entry']=None
 try:apply_entry_retirement(g,path)
 except ValueError:pass
 else:raise AssertionError('Entry detector removed before entry')
 assert len(u._callbacks)==1 and path.exists();g['kernel_entry']={'verified':True}
 apply_entry_retirement(g,path);assert len(u._callbacks)==0
 assert before==bytes(u.mem_read(0x10000,4096)) and regs==[u.reg_read(x) for x in [UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_CPSR]]
 u.emu_start(0x10001,0x10800,count=1000);assert u.reg_read(UC_ARM_REG_R0)==500
print('PASS: exact owned detector removed only after confirmed kernel entry; CPU/RAM unchanged; native execution continued')
