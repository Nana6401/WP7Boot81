import sys,struct
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from gcc_disabled_pll import DisabledPllBank
from qcom_pll8_vote import Pll8Vote,install_handoff,FIRMWARE_PLL8
from instruction_clock import InstructionClock
clock=InstructionClock();bank=DisabledPllBank();install_handoff(bank,clock.now);b=bank.vote_backend
assert bank.read(0x3158)==0;bank.write(0x34c0,0x100);assert bank.read(0x3158)==0
clock.advance_wait(59999);assert bank.read(0x3158)==0
clock.advance_wait(1);assert bank.read(0x3158)==0x10000
try:bank.write(0x3144,0);raise AssertionError('Active PLL reprogrammed')
except RuntimeError:pass
bank.write(0x34c0,0);assert bank.read(0x3158)==0
for parent,valid in [(False,True),(True,False)]:
 c=InstructionClock();m=DisabledPllBank();install_handoff(m,c.now);m.vote_backend.parent_available=parent
 if not valid:m.values[0x314c]=0
 if valid:m.write(0x34c0,0x100)
 else:
  try:m.write(0x34c0,0x100);raise AssertionError('Invalid params accepted')
  except RuntimeError:pass
 c.advance_wait(1000000);assert m.read(0x3158)==0
for value in [-1,0x4000,0x110,0xffffffff]:
 try:b.write(value);raise AssertionError('Unknown vote accepted')
 except RuntimeError:pass
m=DisabledPllBank();m.read(0x3144)
try:install_handoff(m,clock.now);raise AssertionError('Previously observed inputs replaced')
except ValueError:pass
# Execute the exact donor vote and polling path, with virtual time advanced
# only by its native basic blocks; no instruction or register patches.
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys')
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image());u.mem_map(0x10000,0x30000);u.mem_write(0x4ced2c,struct.pack('<I',0x900000));u.mem_write(0x30000,struct.pack('<4I',0,0,0,0x10001));u.reg_write(UC_ARM_REG_SP,0x30000)
c=InstructionClock();m=DisabledPllBank();install_handoff(m,c.now)
u.mmio_map(0x900000,0x4000,lambda u,o,s,d:m.read(o),None,lambda u,o,s,v,d:m.write(o,v),None)
u.hook_add(UC_HOOK_BLOCK,lambda u,a,s,d:c.advance_instructions(max(1,s//2)))
u.emu_start(0x41c61b,0x10000,count=200000)
assert u.reg_read(UC_ARM_REG_PC)==0x10000 and m.read(0x3158)==0x10000
assert c.now()>=60000 and m.record['reads'][-2]['value']==0x10000
assert m.vote_backend.record['events'][0]['operation']=='vote' and m.vote_backend.record['events'][-1]['operation']=='settled'
print('PASS: timed lock boundary; vote removal; missing-parent and invalid-parameter negatives; reserved votes and observed-input replacement rejected; original native donor vote/poll returns after virtual latency')
