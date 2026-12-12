"""VFE AHB branch: AHB_EN8 bit13, haltF1dc bit14.
clock-8960.c vfe_p_clk; available virtual bus parent and1us gate timing.
No camera frame, sensor, CSI transaction, reset completion or DMA added.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class VfeAhbClock(RotAhbClock):
 enable_mask=1<<13;halt_mask=1<<14
 def __init__(self,clock):super().__init__(clock);self.record['scope']=__doc__
