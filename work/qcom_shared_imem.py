"""Bounded shared-IMEM word used by the original qccdi8930 driver.

MSM8960 shared IMEM base2a03f000 follows LK iomap.h. The observed four-byte
words at0/+c start at zero as an explicit virtual retained-input scenario, not
a measured Lumia value. No boot-mode/crash-dump result is asserted or patched.
Only the two observed words are backed; unknown accesses stop.
"""
BASE=0x2a03f000
class SharedImem:
 def __init__(self):
  self.words={0:0,0xc:0};self.record=dict(scope=__doc__,words=self.words,accesses=[])
 def access(self,offset,size,write=False,value=0):
  if offset not in self.words or size!=4 or offset&3 or write and (type(value) is not int or not 0<=value<=0xffffffff):raise RuntimeError('Unsupported shared IMEM access '+hex(offset))
  if write:self.words[offset]=value
  self.record['accesses'].append(dict(offset=hex(offset),write=write,value=self.words[offset]))
  if len(self.record['accesses'])>128:del self.record['accesses'][:-128]
  return self.words[offset]
 def read(self,u,offset,size,data):return self.access(offset,size)
 def write(self,u,offset,size,value,data):self.access(offset,size,True,value)
