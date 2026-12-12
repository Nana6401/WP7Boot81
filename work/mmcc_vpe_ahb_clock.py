"""VPE AHB branch: AHB_EN8 bit16, haltF1dc bit15.
clock-8960.c vpe_p_clk; available virtual bus parent and1us gate timing.
No camera frame, sensor, CSI transaction, reset completion or DMA added.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class VpeAhbClock(RotAhbClock):
 enable_mask=1<<16;halt_mask=1<<15
 def __init__(self,clock):super().__init__(clock);self.record['scope']=__doc__
