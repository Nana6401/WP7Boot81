"""Disabled SLIMbus PGD port bank; explicit virtual 24-port reset profile.
Linux slim-msm.h defines PGD_STAT1004, ports1080+32*n and MSM_SLIM_NPORTS24.
The low status byte reports this virtual capability; no logical address,
connected channel, active port, DMA or completion is asserted.
"""
class DisabledPgd:
 def __init__(self):self.port_count=24;self.control={o:0 for o in (0x1020,0x1024,0x1030,0x1040)};self.record=dict(scope=__doc__,port_count=self.port_count,control=self.control,accesses=[])
 def owns(self,offset):return offset in self.control or offset in (0x1034,0x1038,0x1044,0x1048) or offset==0x1004 or 0x1080<=offset<0x1080+self.port_count*32 or 0x1600<=offset<0x16c0
 def access(self,offset,size,write=False,value=0):
  if size!=4 or offset&3:raise RuntimeError('Unsupported SLIMbus PGD width/alignment')
  if offset in self.control:
   if write:
    if value&~0xffffff:raise RuntimeError('Invalid SLIMbus ownership/IRQ mask')
    self.control[offset]=value
   result=self.control[offset]
  elif offset in (0x1034,0x1038,0x1044,0x1048):
   if write and (offset in (0x1034,0x1044) or value&~0xffffff):raise RuntimeError('Invalid SLIMbus port interrupt access')
   if not write and offset in (0x1038,0x1048):raise RuntimeError('Write-only SLIMbus port interrupt clear')
   result=0
  elif offset==0x1004:
   if write:raise RuntimeError('SLIMbus PGD capabilities are read-only')
   result=self.port_count
  else:
   counter=offset>=0x1600;index,reg=divmod(offset-(0x1600 if counter else 0x1080),32)
   if not 0<=index<(6 if counter else self.port_count) or reg not in ((0,4,8,12,16) if counter else (0,4,8,12,16,20,24)):raise RuntimeError('Unmodeled SLIMbus port register '+hex(offset))
   if write and (reg in (4,8) or value!=0):raise RuntimeError('SLIMbus port activation/configuration needs a port backend')
   result=0
  self.record['accesses'].append(dict(offset=offset,write=write,value=result));del self.record['accesses'][:-128]
  return result
