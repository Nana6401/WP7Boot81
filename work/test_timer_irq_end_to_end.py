import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');from arm_irq_entry import enter_irq
from gicv2_model import GicV2
from qcom_timer_model import QcomTimerBank
from elftools.elf.elffile import ELFFile
from unicorn import *
from unicorn.arm_const import *
with open('work/timer_irq_fixture.o','rb') as f:vector=ELFFile(f).get_section_by_name('.text').data()
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_write(0x10000,bytes.fromhex('07247047'));u.mem_write(0x20000,vector);u.mem_map(GicV2.CPU,4096);u.mem_map(0x0208a000,4096)
now=[0];bank=QcomTimerBank(lambda:now[0]);g=GicV2();g.access(g.DIST,4,True,1);g.access(g.CPU,4,True,1);g.access(g.DIST+0x100,4,True,1<<18);bank.write32(4,100);now[0]=4000000;g.set_line(18,bank.gpt.poll_irq());assert g.next_irq()==18

def io(uc,access,address,size,value,user):
 if g.CPU<=address<g.CPU+4096:
  if access==UC_MEM_READ:uc.mem_write(address,g.access(address,size).to_bytes(size,'little'))
  else:g.access(address,size,True,value)
 else:
  assert access==UC_MEM_WRITE;bank.write32(address-0x0208a000,value);g.set_line(18,bank.gpt.poll_irq())
u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,io,begin=g.CPU,end=g.CPU+4095);u.hook_add(UC_HOOK_MEM_WRITE,io,begin=0x0208a000,end=0x0208afff)
u.cpr_write(15,0,12,0,0,0,False,0x20000);ctl=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(ctl|1<<30)&~(1<<13))
u.reg_write(UC_ARM_REG_CPSR,0x12);u.reg_write(UC_ARM_REG_SP,0x41000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_LR,0x10801);u.reg_write(UC_ARM_REG_PC,0x10001);event=enter_irq(u);u.emu_start(u.reg_read(UC_ARM_REG_PC)|1,0x10800,count=100)
assert u.reg_read(UC_ARM_REG_PC)==0x10800 and u.reg_read(UC_ARM_REG_R4)==7
assert struct.unpack('<I',u.mem_read(0x30000,4))[0]==18
assert g.acknowledgements==[18] and g.eois==[18] and g.next_irq()==1023 and g.active[0]==0
Path('outputs/driver-port/cpu-experiments/timer-irq-end-to-end-tests.json').write_text(json.dumps(dict(passed=True,scope='Synthetic native ARM IRQ-handler fixture, not donor kernel ISR/hardware validation',checks=['Timer match becomes pending IRQ18','IRQ vector entry','Native GICC acknowledge','Native timer reprogram deasserts source','Native EOI clears active state','Exception return resumes guest']),indent=2));print('Timer match -> native vector -> acknowledge -> rearm -> EOI -> return passed')
