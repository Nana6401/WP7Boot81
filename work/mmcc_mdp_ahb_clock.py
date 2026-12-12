"""Virtual MDP AHB gate: AHB_EN bit10, halt vector F bit11.

Layout from clock-8960.c mdp_p_clk. Shared virtual AHB parent is available;
1us transition is synthetic. No display engine, transfer or power state added.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class MdpAhbClock(RotAhbClock):
 enable_mask=1<<10
 halt_mask=1<<11
 def __init__(self,clock,parent_available=True,transition_ns=1000):
  super().__init__(clock,parent_available,transition_ns);self.record['scope']=__doc__
