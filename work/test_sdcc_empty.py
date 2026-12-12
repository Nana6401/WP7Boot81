import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from gicv2_model import GicV2
from qcom_sdcc_empty import EmptySdcc
from qcom_sdcc_idle import SdccIdle
c=InstructionClock();gic=GicV2(1);m=EmptySdcc(c.now,gic);primary=SdccIdle(c.now);primary.extra_hosts={2:m}
assert not hasattr(m,'card') and not hasattr(m,'dma_backend') and m.read(None,0xc,4,None)==0
m.write(None,0,4,3,None);m.write(None,4,4,0x100,None);m.write(None,0x3c,4,4,None);m.write(None,8,4,0x1aa,None);m.write(None,12,4,0x448,None);c.advance_wait(159999);primary.poll();assert m.status_flags==0
c.advance_wait(1);primary.poll();assert m.status_flags==4 and gic.levels.get(135,False) and not gic.levels.get(136,False);assert m.read(None,0x14,4,None)==0
m.write(None,0x38,4,4,None);assert not gic.levels.get(135,False);m.reset(True);assert m.regs[12]==0 and m.status_flags==0
m.reset(False)
try:m.write(None,0x2c,4,1,None)
except RuntimeError:pass
else:raise AssertionError('No-card data transfer accepted')
Path('outputs/verification/sdcc-empty-4250m-tests.json').write_text(json.dumps(dict(passed=True,no_card_or_data_backend=True,cmd8_timeout_ns=160000,background_poll=True,irq=135,primary_irq_unchanged=True,reset=True,data_rejected=True),indent=2));print('PASS: isolated empty SDCC port, derived timeout/IRQ135 and reset; no card/data replies')
