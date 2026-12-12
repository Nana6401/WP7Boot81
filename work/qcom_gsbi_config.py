"""GSBI3/9/12 protocol selection only; virtual reset starts idle (zero).
LK msm_shared/include/gsbi.h: protocol bits6:4, I2C2/SPI3/UART4/I2C_UART6.
No QUP, UART, external-device response or transfer completion provided.
"""
BASE=0x16200000
class GsbiConfig:
 def __init__(self):self.control=0;self.record=dict(scope=__doc__,accesses=[])
 def access(self,offset,size,write=False,value=0):
  if offset!=0 or size!=4 or write and (value&~0x70 or value>>4 not in (0,2,3,4,6)):raise RuntimeError('Unsupported GSBI protocol configuration')
  if write:self.control=value
  self.record['accesses'].append(dict(write=write,value=self.control));del self.record['accesses'][:-128]
  return self.control
 def read(self,u,offset,size,data):return self.access(offset,size)
 def write(self,u,offset,size,value,data):self.access(offset,size,True,value)
