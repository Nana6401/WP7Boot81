"""Secondary SDCC host with explicitly no attached card or data backend.
Reuses bounded host configuration/CMD0 send and CMD8 response-timeout behavior.
SDCC2 core12180000 / IRQ135 from devices-8960.c and irqs-8930.h.
No primary eMMC/FFU/card state is cloned, and unsupported probes/transfers fail.
"""
from qcom_sdcc_idle import SdccIdle
class EmptySdcc(SdccIdle):
 def __init__(self,clock,gic,irq=135):
  super().__init__(clock,gic);self.irq=irq;self.record.update(scope=__doc__,card_present=False,irq=irq)
 def update_irq(self):
  if self.gic is not None:self.gic.set_line(self.irq,bool((self.status_flags|(self.fifo.status() if hasattr(self,'fifo') else 0))&(self.regs[0x3c]|self.regs[0x40])))
