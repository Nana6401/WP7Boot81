"""IJPEG AHB: AHB_EN8 bit5, halt vector F1dc bit9.
clock-8960.c ijpeg_p_clk. Available virtual AHB parent and1us gate delay
match the existing AHB model. No JPEG engine, reset completion or DMA added.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class IjpegAhbClock(RotAhbClock):
 enable_mask=1<<5;halt_mask=1<<9
 def __init__(self,clock):super().__init__(clock);self.record['scope']=__doc__
