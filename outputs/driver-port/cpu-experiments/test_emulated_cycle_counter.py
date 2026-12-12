import sys,json
from pathlib import Path
sys.path.insert(0,'work');from emulated_cycle_counter import EmulatedCycleCounter
now=[100];counter=EmulatedCycleCounter(5000000,lambda:now[0]);assert counter.read32()==0;now[0]+=2000;assert counter.read32()==10
counter.write32(0xfffffffc);now[0]+=1000;assert counter.read32()==1
counter.write32(7);assert counter.read32()==7
now[0]-=1
try:counter.read32();raise AssertionError('Backwards clock accepted')
except RuntimeError:pass
Path('outputs/driver-port/cpu-experiments/cycle-counter-tests.json').write_text(json.dumps(dict(passed=True,scope='Injected-clock arithmetic controls only; no physical timing measurement',checks=['Rate conversion','32-bit wrap','Counter reset','Backwards clock rejection']),indent=2));print('Four counter arithmetic controls passed')
