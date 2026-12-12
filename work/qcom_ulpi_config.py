"""Timed ULPI viewport with rising/falling interrupt-enable latches only.
LK hsusb.h: RUN30/WRITE29, address23:16, write7:0/read15:8.
Linux ulpi.h: interrupt enable rise0d/fall10; SET/CLEAR aliases+1/+2.
One microsecond is a virtual transaction latency, not measured PHY timing.
No ID, VBUS, cable, enumeration or USB transfer result is manufactured.
"""
class UlpiConfig:
 def __init__(self,usb):
  self.usb=usb;self.registers={0xd:0,0x10:0};self.viewport=0;self.pending=None;self.record=dict(scope=__doc__,registers=self.registers,completed=0,accesses=[])
 def access(self,size,write=False,value=0):
  usb=self.usb
  if size!=4:raise RuntimeError('Unsupported ULPI viewport width')
  if self.pending is not None and usb.clock()>=self.pending['deadline'] and usb.clock_backend.halt_bits_clear() and usb.phy_ctrl==2 and usb.portsc==0x80000000:
   p=self.pending;base=p['base'];data=p['data']
   if p['write']:
    self.registers[base]=data if p['alias']==0 else self.registers[base]|data if p['alias']==1 else self.registers[base]&~data
   self.viewport=(self.viewport&~(1<<30))|(self.registers[base]<<8 if not p['write'] else 0);self.pending=None;self.record['completed']+=1
  if write:
   if self.pending is not None or value&~0x60ff00ff or not value&(1<<30):raise RuntimeError('Unsupported/busy ULPI viewport command')
   address=(value>>16)&255;writing=bool(value&(1<<29));data=value&255
   base=next((b for b in self.registers if b<=address<=b+2),None)
   if base is None or data&~0x1f or not writing and (data or address!=base):raise RuntimeError('Unmodeled ULPI PHY register '+hex(address))
   if usb.clock is None or usb.clock_backend is None:raise RuntimeError('ULPI requires timed source-clock backend')
   self.viewport=value;self.pending=dict(base=base,alias=address-base,write=writing,data=data,deadline=usb.clock()+1000)
  self.record['accesses'].append(dict(write=write,value=self.viewport));del self.record['accesses'][:-128]
  return self.viewport
