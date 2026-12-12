"""Cold virtual SMEM input: no firmware-initialized heap or modem peer.
LK msm_shared/smem.h layout: proc_comm[4]=64, version_info[32]=128,
heap_info.initialized at offset0xc0. The heap header is zero; allocation flags are zero (unallocated), bounded by the donor limit425.
Zero describes this virtual no-peer scenario, not measured Lumia contents.
"""
BASE=0x80000000
class ColdSmem:
 def __init__(self):self.record=dict(scope=__doc__,reads=0,initialized=0)
 def read(self,u,offset,size,data):
  if size!=4 or not (offset in (0xc0,0xc4,0xc8,0xcc) or 0xd0<=offset<=0x1b60 and (offset-0xd0)%16==0):raise RuntimeError('Unmodeled SMEM heap/peer input '+hex(offset))
  self.record['reads']+=1;return 0
 def write(self,u,offset,size,value,data):raise RuntimeError('SMEM peer/heap initialization is not implemented')
 def read_high(self,u,offset,size,data):return self.read(u,offset+4096,size,data)
