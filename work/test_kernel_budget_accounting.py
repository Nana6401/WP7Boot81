import sys,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
rows=[]
for slice_count in [1,2,5,100]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('002001300328fcdb7047'));u.reg_write(UC_ARM_REG_LR,0x10801);u.reg_write(UC_ARM_REG_PC,0x10001);stats=dict(block_estimate=0,exact_fixture_instructions=0)
 def block(uc,address,size,data):stats['block_estimate']+=uc.ctl_request_cache(address)[1]
 def instruction(uc,address,size,data):stats['exact_fixture_instructions']+=1
 u.hook_add(UC_HOOK_BLOCK,block);u.hook_add(UC_HOOK_CODE,instruction)
 for n in range(30):
  u.emu_start(u.reg_read(UC_ARM_REG_PC)|1,0x10800,count=slice_count)
  if u.reg_read(UC_ARM_REG_PC)==0x10800:break
 assert u.reg_read(UC_ARM_REG_PC)==0x10800 and stats['exact_fixture_instructions']==11
 assert stats['block_estimate']>=11
 rows.append(dict(slice=slice_count,**stats))
Path('outputs/driver-port/cpu-experiments/kernel-budget-accounting-tests.json').write_text(json.dumps(dict(passed=True,scope='Block accounting across bounded resumes; final partial blocks intentionally overcount, exact fixture hook used only as a control',cases=rows),indent=2));print('Budget accounting controls passed across four resume sizes')
