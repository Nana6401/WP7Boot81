import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig
from mmcc_gfx_axi_clock import VcodecAxiClock
from mmcc_reset_lines import LINES
c=InstructionClock();m=MmccConfig(c.now);b=m.vcodec_axi_clock=VcodecAxiClock(m.registers,c.now)
m.access(b.control_offset,4,True,m.registers[b.control_offset]|b.enable_mask);c.advance_wait(1000);assert not m.access(b.status_offset,4)&b.halt_mask
for bit in (4,5,7):
 m.access(0x208,4,True,1<<bit);assert m.access(b.status_offset,4)&b.halt_mask and m.record['reset_lines']['vcodec_axi'+str(bit)]
 m.access(0x208,4,True,0);assert m.access(b.status_offset,4)&b.halt_mask;c.advance_wait(1000);assert not m.access(b.status_offset,4)&b.halt_mask
for name in ('gfx3d_ahb','vcodec_ahb','rot_ahb','vfe_ahb','vpe_ahb','gfx3d_core','vcodec_core','rot_core','vfe_core','vpe_core'):
 off,bit=LINES[name];m.access(off,4,True,1<<bit);assert m.record['reset_lines'][name];m.access(off,4,True,0);assert not m.record['reset_lines'][name]
Path('outputs/verification/multimedia-resets-4b-tests.json').write_text(json.dumps(dict(passed=True,vcodec_axi_hold_and_timed_restart=True,ahb_core_latches=True,no_engine_completion=True),indent=2));print('PASS: VCODEC AXI reset hold/restart and documented multimedia reset latches')
