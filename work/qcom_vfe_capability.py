"""Read-only virtual VFE3.2 capability, physical04500000 offset0.
Primary devices-8960.c vfe32 resource and msm_vfe32.h VFE32_HW_NUMBER3030b.
Revision is an explicit virtual profile, not a measured Lumia device value.
Requires available modeled AHB and power; no reset, sensor, frames, IRQ or DMA.
"""
BASE=0x04500000
class VfeCapability:
 def __init__(self,ahb,power):self.ahb=ahb;self.power=power;self.record=dict(scope=__doc__,revision=0x3030b,reads=0)
 def read(self,u,offset,size,data):
  if offset!=0 or size!=4:raise RuntimeError('Unmodeled VFE capability/status read')
  self.ahb.settle()
  if not self.ahb.running or not self.power.status():raise RuntimeError('VFE capability requires AHB clock and powered rail')
  self.record['reads']+=1;return self.record['revision']
 def write(self,u,offset,size,value,data):raise RuntimeError('VFE engine/reset commands require a processing backend')
