"""GFX3D AHB_EN8 bit3 / DBG_BUS_VEC_F1dc bit4 (clock-8960.c).
Available virtual bus parent and1us gate timing only; no GPU/command engine.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class Gfx3dAhbClock(RotAhbClock):
 enable_mask=1<<3;halt_mask=1<<4
 def __init__(self,clock):super().__init__(clock);self.record['scope']=__doc__
