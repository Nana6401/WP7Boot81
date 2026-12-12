"""VCODEC AHB branch: AHB_EN8 bit11, haltF1dc bit12.
clock-8960.c vcodec_p_clk; available virtual bus parent and1us gate timing.
No camera frame, sensor, CSI transaction, reset completion or DMA added.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class VcodecAhbClock(RotAhbClock):
 enable_mask=1<<11;halt_mask=1<<12
 def __init__(self,clock):super().__init__(clock);self.record['scope']=__doc__
