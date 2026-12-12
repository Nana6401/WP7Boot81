import sys,json
from pathlib import Path
sys.path.insert(0,'work');from qcom_timer_model import QcomTimerBank
from gicv2_model import GicV2
now=[0];b=QcomTimerBank(lambda:now[0]);g=GicV2();irq=18;d=g.DIST;c=g.CPU
b.write32(4,100);assert not b.gpt.poll_irq();now[0]=4000000;assert b.gpt.poll_irq();g.set_line(irq,True);assert g.next_irq()==1023
g.access(d,4,True,1);g.access(c,4,True,1);g.access(d+0x100,4,True,1<<irq);assert g.next_irq()==irq
assert g.access(c+0xc,4)==irq;assert g.active[0]&(1<<irq);assert g.next_irq()==1023
b.write32(4,1000);g.set_line(irq,b.gpt.poll_irq());g.access(c+0x10,4,True,irq);assert g.next_irq()==1023 and not g.active[0]&(1<<irq)
now[0]=40000000;g.set_line(irq,b.gpt.poll_irq());assert g.next_irq()==irq
Path('outputs/driver-port/cpu-experiments/timer-gic-routing-tests.json').write_text(json.dumps(dict(passed=True,checks=['Match crossing asserts timer line','Disabled distributor/CPU masks delivery','Enabled PPI becomes eligible','Acknowledge sets active and masks same-priority nesting','Reprogram clears source before EOI','Subsequent deadline reasserts'],scope='Timer/GIC routing state model, CPU exception entry separately tested'),indent=2));print('Timer match through GIC acknowledge/rearm/EOI controls passed')
