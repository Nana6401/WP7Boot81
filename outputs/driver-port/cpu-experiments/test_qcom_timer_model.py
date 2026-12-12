import sys,json,struct
from pathlib import Path
sys.path.insert(0,'work');from qcom_timer_model import QcomTimerBank,reserve_timer_page
now=[0];bank=QcomTimerBank(lambda:now[0]);assert bank.read32(0x28)==0;now[0]=1000000;assert bank.read32(0x28)==6750
bank.write32(0x2c,0);old=bank.read32(0x28);now[0]+=1000000;assert bank.read32(0x28)==old
bank.write32(0x30,0);assert bank.read32(0x28)==0;bank.write32(0x2c,1);now[0]+=1000000;assert bank.read32(0x28)==6750
bank.dgt.value=0xfffffffc;bank.dgt.epoch=now[0];now[0]+=1000;assert bank.read32(0x28)==2
before=[dict(type=7,physical_start=0x02000000,pages=256,attributes=9)];after=reserve_timer_page(before);assert [(d['type'],d['physical_start'],d['pages']) for d in after]==[(7,0x02000000,10),(11,0x0200a000,1),(7,0x0200b000,245)];assert sum(d['pages'] for d in after)==256
for op in [lambda:bank.read32(0x100),lambda:bank.write32(0x34,0),lambda:bank.write32(0x2c,4)]:
 try:op();raise AssertionError('Unsupported operation accepted')
 except ValueError:pass
Path('outputs/driver-port/cpu-experiments/qcom-timer-model-tests.json').write_text(json.dumps(dict(passed=True,scope='Controlled-clock donor MMIO model tests; no interrupts delivered or phone hardware validated',checks=['6.75 MHz advancement','Disable freezes time','Clear resets count','Enable resumes time','32-bit wrap','MMIO page excluded from RAM without losing pages','Unknown accesses/dividers rejected']),indent=2));print('Qualcomm timer and memory-exclusion controls passed')
