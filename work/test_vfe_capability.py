import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from instruction_clock import InstructionClock
from mmcc_vfe_ahb_clock import VfeAhbClock
from mmcc_vfe_power import VfePower
from qcom_vfe_capability import VfeCapability,BASE
c=InstructionClock();ahb=VfeAhbClock(c.now);regs={};power=VfePower(regs,c.now);v=VfeCapability(ahb,power)
try:v.read(None,0,4,None)
except RuntimeError:pass
else:raise AssertionError('Unpowered ID read')
ahb.request(True);power.write(0x11f);c.advance_wait(2000);u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('1a687047'));u.mmio_map(BASE,4096,v.read,None,v.write,None);u.reg_write(UC_ARM_REG_R3,BASE);u.reg_write(UC_ARM_REG_LR,0x10801);u.emu_start(0x10001,0x10800,count=2);assert u.reg_read(UC_ARM_REG_R2)==0x3030b
for f in (lambda:v.read(None,4,4,None),lambda:v.read(None,0,1,None),lambda:v.write(None,4,4,1,None)):
 try:f()
 except RuntimeError:pass
 else:raise AssertionError('Unknown VFE/command access accepted')
power.rail_available=False
try:v.read(None,0,4,None)
except RuntimeError:pass
else:raise AssertionError('Rail loss ignored')
Path('outputs/verification/vfe-capability-4250m-tests.json').write_text(json.dumps(dict(passed=True,native_readonly_id=True,virtual_revision='0x3030b',clock_power_dependency=True,unknown_status_and_all_commands_rejected=True),indent=2));print('PASS: native VFE ID read with power/clock dependencies; unmodeled status/commands rejected')
