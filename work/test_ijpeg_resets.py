import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig
c=InstructionClock();m=MmccConfig(c.now);b=m.aux_axi_clocks['ijpeg'];m.access(b.control_offset,4,True,b.enable_mask);c.advance_wait(1000);assert not m.access(b.status_offset,4)&b.halt_mask
for off,bit,name in ((0x208,14,'ijpeg_axi'),(0x20c,7,'ijpeg_ahb'),(0x210,9,'ijpeg_core')):
 m.access(off,4,True,1<<bit);assert m.record['reset_lines'][name]
 if off==0x208:assert m.access(b.status_offset,4)&b.halt_mask
 m.access(off,4,True,0);assert not m.record['reset_lines'][name]
 if off==0x208:
  assert m.access(b.status_offset,4)&b.halt_mask;c.advance_wait(1000);assert not m.access(b.status_offset,4)&b.halt_mask
Path('outputs/verification/ijpeg-reset-3750m-tests.json').write_text(json.dumps(dict(passed=True,reset_lines=['ijpeg_axi','ijpeg_ahb','ijpeg_core'],axi_reset_halt_and_timed_restart=True,no_engine_completion=True),indent=2));print('PASS: IJPEG AXI/AHB/core reset latches, AXI hold and timed restart; no engine completion')
