"""Virtual DSI1 AHB gates, not DSI PHY or panel behavior.

clock-8960.c: master AHB_EN bit9 / vector F bit19; slave bit18 / halt bit21.
Explicit available virtual AHB parent and1us latency; no transfer/IRQ effects.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class DsiMasterAhb(RotAhbClock):
 enable_mask=1<<9
 halt_mask=1<<19
 def __init__(self,clock,parent_available=True):
  super().__init__(clock,parent_available,1000);self.record.update(scope=__doc__,name='dsi1_master_ahb')
class DsiSlaveAhb(RotAhbClock):
 enable_mask=1<<18
 halt_mask=1<<21
 def __init__(self,clock,parent_available=True):
  super().__init__(clock,parent_available,1000);self.record.update(scope=__doc__,name='dsi1_slave_ahb')
