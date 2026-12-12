"""Native MMIO gate requests and derived halt state, direct and translated."""
import sys,struct,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_mmcc_config import MmccConfig,BASE
from instruction_clock import InstructionClock
cases=[]
for translated,branch in [(t,b) for t in (False,True) for b in ('gfx','vcodec','A','B','ijpeg','imem','gmem','jpegd','vpe','rot','vfe')]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000)
 c=InstructionClock();m=MmccConfig(c.now);gate=m.gfx_axi_clock if branch=='gfx' else m.vcodec_axi_clock if branch=='vcodec' else m.vcodec_axi_extra[branch] if branch in ('A','B') else m.aux_axi_clocks[branch];u.mmio_map(BASE,4096,m.read,None,m.write,None);va=0x86c00000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(va,4096)],0x40000);u.mem_write(0x40000,tables)
  first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];pte=(first&~1023)+((va>>12)&255)*4;u.mem_write(pte,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
 u.mem_write(0x10000,bytes.fromhex('01607047'));u.mem_write(0x10010,bytes.fromhex('03687047'))
 def write(value):
  u.reg_write(UC_ARM_REG_R0,va+gate.control_offset);u.reg_write(UC_ARM_REG_R1,value);u.reg_write(UC_ARM_REG_LR,0x10801);u.emu_start(0x10001,0x10800,count=2)
 def status():
  u.reg_write(UC_ARM_REG_R0,va+gate.status_offset);u.reg_write(UC_ARM_REG_LR,0x10801);u.emu_start(0x10011,0x10800,count=2);return u.reg_read(UC_ARM_REG_R3)
 assert status()==0xffffffff;write(gate.enable_mask);assert status()==0xffffffff
 c.advance_wait(999);assert status()==0xffffffff;c.advance_wait(1);assert status()==(0xffffffff^gate.halt_mask)
 write(0);c.advance_wait(1000);assert status()==0xffffffff
 gate.axi_parent_available=False;write(gate.enable_mask);c.advance_wait(1000);assert status()==0xffffffff
 gate.axi_parent_available=True;assert status()==0xffffffff;c.advance_wait(1000);assert status()==(0xffffffff^gate.halt_mask)
 if gate.reset_mask:
  m.registers[gate.reset_offset]|=gate.reset_mask;assert status()==0xffffffff
  m.registers[gate.reset_offset]&=~gate.reset_mask;assert status()==0xffffffff;c.advance_wait(1000);assert status()==(0xffffffff^gate.halt_mask)
 before=dict(m.registers)
 try:write(1<<31)
 except RuntimeError:pass
 else:raise AssertionError('8960-only gate accepted in8930 profile')
 assert before==m.registers
 cases.append(dict(branch=branch,translated=translated,native_gate_request=True,exact_halt_bit=True,no_early_completion=True,parent_loss_and_reset_block_gate=True,unsupported_profile_rejected=True))
Path('outputs/verification/mmcc-gfx-axi-20261207.json').write_text(json.dumps(dict(passed=True,cases=cases),indent=2))
print('PASS: native direct/translated GFX/video AXI gates, timed halt, parent/reset blocking, disable and invalid-profile rejection')
