"""Virtual MDP LUT gate: CC0x16c bit0, vector I0x1e8 halt bit13.

clock-8960.c defines MDP core as the parent. This gate follows its parent's
state after a declared1us transition; no LUT memory/engine/completion modeled.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class MdpLutClock(RotAhbClock):
 control_offset=0x16c
 status_offset=0x1e8
 enable_mask=1
 halt_mask=1<<13
 def __init__(self,parent,clock):
  self.parent=parent;super().__init__(clock,False,1000);self.record['scope']=__doc__
 def settle(self):
  self.parent.settle();self.parent_available=self.parent.running
  super().settle()
  if self.clock()>=self.deadline and not self.pending:self.running=self.requested and self.parent_available
  self.record['parent_available']=self.parent_available;self.record['running']=self.running
