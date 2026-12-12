import sys,struct
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
from gicv2_model import GicV2
from qcom_rpm_model import RpmModel,BASE
from arm_irq_entry import enter_irq

def setup(edge=True):
 g=GicV2(1);g.access(g.DIST,4,True,1);g.access(g.CPU,4,True,1)
 g.access(g.DIST+0x104,4,True,1<<19);g.access(g.DIST+0x800+51,1,True,1)
 g.access(g.DIST+0xc0c,4,True,2<<(3*2) if edge else 0)
 return g
g=setup();g.set_line(51,True);g.set_line(51,True);assert g.acknowledge()==51
g.access(g.CPU+0x10,4,True,51);assert g.next_irq()==1023 and g.levels[51]
g.set_line(51,False);g.set_line(51,True);g.set_line(51,False);assert g.next_irq()==51
assert g.acknowledge()==51;g.set_line(51,True);g.access(g.CPU+0x10,4,True,51);assert g.next_irq()==51
assert g.acknowledge()==51;g.access(g.CPU+0x10,4,True,51);assert g.next_irq()==1023
g=setup(False);g.set_line(51,True);assert g.acknowledge()==51;g.access(g.CPU+0x10,4,True,51);assert g.next_irq()==51
g.set_line(51,False);assert g.next_irq()==1023
for irq in range(16,288):
 g=GicV2(1);word=0xc00+(irq//16)*4;bit=2<<((irq%16)*2)
 g.access(g.DIST+word,4,True,bit);assert g.edge_triggered(irq)
 g.set_line(irq,True);g.set_line(irq,False);assert g.pending[irq//32]&(1<<(irq%32))
 g.access(g.DIST+0x280+(irq//32)*4,4,True,1<<(irq%32));assert not g.pending[irq//32]&(1<<(irq%32))
 assert all(not g.edge_triggered(other) for other in range(16,288) if other!=irq)

# Native ISR deliberately defers RPM acknowledgement clearing until later.
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000)
g=setup();m=RpmModel(g);u.mmio_map(BASE,4096,m.read,None,m.write,None)
u.mmio_map(g.CPU,4096,lambda u,o,s,d:g.access(g.CPU+o,s),None,lambda u,o,s,v,d:g.access(g.CPU+o,s,True,v),None)
for off,v in [(0x400,3),(0x648,4),(0x40c,1),(0x42c,8)]:m.write(u,off,4,v,None)
m.ipc_write(u,8,4,4,None);assert g.next_irq()==51
with open('work/rpm_deferred_irq_fixture.o','rb') as f:u.mem_write(0x20000,ELFFile(f).get_section_by_name('.text').data())
u.mem_write(0x11000,bytes.fromhex('07247047'));u.cpr_write(15,0,12,0,0,0,False,0x20000)
ctl=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(ctl|1<<30)&~(1<<13))
u.reg_write(UC_ARM_REG_CPSR,0x12);u.reg_write(UC_ARM_REG_SP,0x41000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_PC,0x11001)
assert enter_irq(u);u.emu_start(u.reg_read(UC_ARM_REG_PC)|1,0x11002,count=100)
assert u.reg_read(UC_ARM_REG_R4)==7 and g.acknowledgements==[51] and g.eois==[51]
assert g.levels[51] and m.ctrl[15]==1 and g.next_irq()==1023
m.write(u,0x45c,4,0,None);m.write(u,0x43c,4,0,None);assert not g.levels[51]
m.write(u,0x40c,4,1,None);m.write(u,0x42c,4,8,None);m.ipc_write(u,8,4,4,None);assert g.next_irq()==51
print('272 configurable IRQ edge latches, level re-pend, falling-edge retention, active-edge retention, native deferred RPM clear/EOI/return and next request passed')
