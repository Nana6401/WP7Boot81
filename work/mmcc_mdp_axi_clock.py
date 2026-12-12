"""Virtual MDP AXI gate: MAXI_EN bit23, halt vector E bit8.

Layout from clock-8960.c mdp_axi_clk. Shared virtual AXI parent is available;
1us transition is synthetic. No display engine, transfer or power state added.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class MdpAxiClock(RotAhbClock):
 control_offset=0x18
 status_offset=0x1d8
 enable_mask=1<<23
 halt_mask=1<<8
 def __init__(self,clock,parent_available=True,transition_ns=1000):
  super().__init__(clock,parent_available,transition_ns);self.record['scope']=__doc__
