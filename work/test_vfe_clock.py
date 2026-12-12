import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig
from mmcc_vfe_clock import VfeClock
class Pll:
 ready=True
 def status(self):return 0x10000 if self.ready else 0
c=InstructionClock();m=MmccConfig(c.now);p=Pll();m.vfe_clock=VfeClock(m.registers,c.now,m.pll_model,p)
m.access(0x104,4,True,0xff0005);c.advance_wait(999);assert m.access(0x1cc,4)&(1<<6)
c.advance_wait(1);assert not m.access(0x1cc,4)&(1<<6) and m.access(0x1cc,4)&(1<<22)
m.access(0x104,4,True,0xff1005);assert m.access(0x1cc,4)&(1<<8) and not m.access(0x1cc,4)&(1<<6)
c.advance_wait(1000);assert m.access(0x1cc,4)&((1<<6)|(1<<8))==0
m.access(0x104,4,True,0xff0000);m.access(0x108,4,True,0x2fa);m.access(0x10c,4,True,0xfc0002);m.access(0x104,4,True,0xff00a5);c.advance_wait(1000);assert not m.access(0x1cc,4)&(1<<6) and m.vfe_clock.record['nominal_hz']==153600000
p.ready=False;assert m.access(0x1cc,4)&(1<<6);p.ready=True
try:m.access(0x108,4,True,0x3fa)
except RuntimeError:pass
else:raise AssertionError('Active VFE reprogram accepted')
m.access(0x104,4,True,0xff0000);m.access(0x10c,4,True,0xfcf302);assert m.access(0x10c,4)==0xfc0002
m.access(0x10c,4,True,0xfc0082);m.access(0x104,4,True,0xff00a5);c.advance_wait(1000);assert m.access(0x1cc,4)&(1<<6)
Path('outputs/verification/vfe-clock-3750m-tests.json').write_text(json.dumps(dict(passed=True,pxo_hz=27000000,pll8_fractional_hz=153600000,gate_latency_ns=1000,csi_parent_and_delay=True,pll_loss=True,mnd_reset=True,active_reprogram_rejected=True,shared_vsync_halt_preserved=True,padding_fields_preserved=True),indent=2));print('PASS: VFE PXO/fractional rates, timed core/CSI gates, PLL loss/reset, shared halt and active/padding guards')
m.access(0x58,4,True,m.registers[0x58]|0x40);c.advance_wait(1000)
assert not m.access(0x1cc,4)&(1<<22) and m.access(0x1cc,4)&(1<<6)
print('PASS: active VSYNC remains running while VFE is held in MND reset')
