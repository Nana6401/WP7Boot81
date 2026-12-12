import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
import pefile
from qcom_bam_control import BamControl,BASE
from gicv2_model import GicV2
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/QCHalExtQ8x60Bam.dll')
for pipe in (0,1):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,0x40000);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image())
 m=BamControl();ic=GicV2(1);m.state.update(ctrl=2,irq_mask=1<<pipe);m.pipes[pipe].update(irq_status=0x21,irq_enable=0x31)
 class Backend:
  def irq_sources(self):return sum(1<<n for n,x in enumerate(m.pipes) if x['irq_status']&x['irq_enable'])
  def update_irq(self):ic.set_line(130,bool(self.irq_sources()&m.state['irq_mask']))
 m.dma_backend=Backend();m.dma_backend.update_irq();u.mmio_map(BASE,8192,m.read,None,m.write,None)
 u.mem_write(0x308c0,struct.pack('<I',1<<pipe));u.reg_write(UC_ARM_REG_R0,0x30000);u.reg_write(UC_ARM_REG_R4,BASE)
 # Original HAL read-source/ack-summary/cache-source sequence.
 u.emu_start(0x4017e3,0x401808,count=100)
 assert int.from_bytes(u.mem_read(0x3009c,4),'little')==1<<pipe and m.pipes[pipe]['irq_status']==0x21 and ic.levels[130]
 m.write(u,0x14+0x80*pipe,4,0x21,None);assert not ic.levels[130] and m.read(u,0xf8c,4,None)==0
print('PASS: original HAL summary acknowledgement for both pipes, status retained until real pipe W1C, level IRQ deasserts on pipe clear')
