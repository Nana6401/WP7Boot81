"""64-pin virtual MPM configuration only; no armed wake/sleep-event backend."""
import copy
REQ=0x9d8
ACK=0xdf8
class MpmConfig:
 def __init__(self):
  self.request=[0]*8;self.pending=[0]*2
  self.record=dict(profile=dict(pins=64,origin='Explicit virtual configuration profile, not measured Lumia 800 capabilities',armed_wake_supported=False),request_words=self.request,pending=self.pending,committed=None,notifications=0,access_count=0,accesses=[])
 @staticmethod
 def contains(offset):return REQ<=offset<REQ+32 or ACK<=offset<ACK+8
 def check(self,off,size):
  if size!=4 or off&3 or not self.contains(off):raise RuntimeError('Unsupported vMPM register/width/alignment')
 def log(self,op,off,value):
  self.record['access_count']+=1;self.record['accesses'].append(dict(operation=op,offset=hex(off),value=value))
  if len(self.record['accesses'])>128:del self.record['accesses'][:-128]
 def read(self,off,size):
  self.check(off,size);value=self.request[(off-REQ)//4] if off<REQ+32 else self.pending[(off-ACK)//4]
  self.log('read',off,value);return value
 def write(self,off,size,value):
  self.check(off,size)
  if off>=ACK:raise RuntimeError('vMPM pending status is read-only; clear through request bank')
  if type(value) is not int or not 0<=value<=0xffffffff:raise RuntimeError('Invalid vMPM configuration word')
  self.request[(off-REQ)//4]=value;self.log('write',off,value)
 def notify(self):
  if any(self.request[:2]):raise RuntimeError('vMPM armed wake inputs require a wake-event backend')
  # Commit request SRAM to the virtual controller; no IRQ or success flag invented.
  for i in range(2):self.pending[i]&=~self.request[6+i]
  self.record['committed']=copy.deepcopy(self.request);self.record['notifications']+=1
