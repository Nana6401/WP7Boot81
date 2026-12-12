import sys,json
from pathlib import Path
sys.path.insert(0,'work');from instruction_clock import InstructionClock
from qcom_timer_model import QcomTimerBank,create_timer_banks
from emulated_cycle_counter import EmulatedCycleCounter
c=InstructionClock();bank=QcomTimerBank(c.now);pmu=EmulatedCycleCounter(clock=c.now);c.advance_instructions(1000000);assert c.now()==1000000 and bank.read32(0x28)==6750 and pmu.read32()==5000
c.advance_wait();assert c.now()==1010000
x=InstructionClock(3000000000);y=InstructionClock(3000000000)
for _ in range(100):x.advance_instructions(1)
y.advance_instructions(100);assert (x.ns,x.fraction)==(y.ns,y.fraction)
all_clock=InstructionClock();banks=create_timer_banks(all_clock.now);all_clock.advance_instructions(1000000)
assert len(banks)==3 and all(b.dgt.count()==6750 and b.gpt.count()==32 for b in banks.values())
Path('outputs/verification/instruction-clock-tests.json').write_text(json.dumps(dict(passed=True,scope='Diagnostic virtual timing, not a CPU performance/phone timing measurement',checks=['Coupled DGT/PMU progress','Bounded explicit wait advancement','Batch-independent fractional accounting','All shared/per-CPU banks use the same clock']),indent=2));print('Instruction clock and coupled counter controls passed')
