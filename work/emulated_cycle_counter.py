"""Explicit host-monotonic counter for offline CPU-time diagnostics, not phone timing."""
import time
class EmulatedCycleCounter:
 def __init__(self,hz=5000000,clock=time.perf_counter_ns):
  if not isinstance(hz,int) or not 1<=hz<=0xffffffff:raise ValueError('Invalid modeled frequency')
  self.hz=hz;self.clock=clock;self.epoch=clock();self.base=0
 def read32(self):
  elapsed=self.clock()-self.epoch
  if elapsed<0:raise RuntimeError('Counter clock moved backwards')
  return (self.base+elapsed*self.hz//1000000000)&0xffffffff
 def write32(self,value):
  if not 0<=value<=0xffffffff:raise ValueError('Non-u32 counter value')
  self.epoch=self.clock();self.base=value
