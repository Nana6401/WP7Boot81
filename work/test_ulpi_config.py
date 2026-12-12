import sys,pickle
sys.path[:0]=['work','work/analysis-deps']
from qcom_usb_config import UsbConfig
from qcom_ulpi_config import UlpiConfig
from instruction_clock import InstructionClock
class Clock:
 ready=True
 def halt_bits_clear(self):return int(self.ready)
c=InstructionClock();parent=Clock();usb=UsbConfig(c.now,parent);usb.portsc=0x80000000;usb.phy_ctrl=2;usb.ulpi=UlpiConfig(usb)
u=usb.ulpi
u.access(4,True,0x600d0004);c.advance_wait(999);assert u.access(4)&0x40000000 and u.registers[0xd]==0
c.advance_wait(1);assert not u.access(4)&0x40000000 and u.registers[0xd]==4
for command,expected in ((0x600e0002,6),(0x600f0004,2)):
 u.access(4,True,command);c.advance_wait(1000);assert not u.access(4)&0x40000000 and u.registers[0xd]==expected
u.access(4,True,0x400d0000);c.advance_wait(1000);assert u.access(4)&0xff00==0x200
parent.ready=False;u.access(4,True,0x60100004);c.advance_wait(10000);assert u.access(4)&0x40000000
parent.ready=True;usb.phy_ctrl=3;assert u.access(4)&0x40000000
usb.phy_ctrl=2;assert not u.access(4)&0x40000000
v=pickle.loads(pickle.dumps(usb));assert v.ulpi.usb is v and v.ulpi.registers==u.registers
for value in (0x60000000,0x600d0080,0xe00d0004,0x400e0000):
 try:u.access(4,True,value)
 except RuntimeError:pass
 else:raise AssertionError(hex(value))
print('PASS: ULPI timed mask writes/readback/set-clear aliases, clock/reset holds, persistence and unknown-field guards')
