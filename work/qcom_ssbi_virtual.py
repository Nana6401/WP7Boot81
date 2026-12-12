"""Explicit virtual PM8038 byte bank and SSBI arbiter, not Lumia hardware.

Command/status layout: Linux v4.0 drivers/mfd/ssbi.c, lines49-59,168-223.
The 5us transaction delay and zero-initialized writable bank are declared
virtual inputs; analog engines, interrupts and physical power are absent.
"""
CONFIG=0x18000000
COMMAND=0x18001000
REFERENCE='https://raw.githubusercontent.com/torvalds/linux/v4.0/drivers/mfd/ssbi.c'
def relocate_acpi(raw):
 """Change only the exact donor PMIC.PMCF resource package in a table copy."""
 import struct
 pattern=bytes.fromhex('504d4346000843464730121609010c000030000b00020c000050000a4000000000a443464730')
 if raw[:4]!=b'DSDT' or len(raw)<36 or struct.unpack_from('<I',raw,4)[0]!=len(raw) or sum(raw)%256:raise ValueError('Invalid source DSDT')
 if raw.count(pattern)!=1:raise ValueError('Donor PMCF layout differs; refusing broad AML rewrite')
 at=raw.index(pattern);updated=bytearray(raw)
 # Offsets are checked against the exact package above, including both DWords.
 assert struct.unpack_from('<I',updated,at+15)[0]==0x300000
 assert struct.unpack_from('<I',updated,at+23)[0]==0x500000
 struct.pack_into('<I',updated,at+15,CONFIG);struct.pack_into('<I',updated,at+23,COMMAND)
 updated[9]=0;updated[9]=(-sum(updated))&255
 return bytes(updated)
class SsbiArbiter:
 def __init__(self,clock):
  self.clock=clock;self.bank=bytearray(0x8000);self.bank[2]=0xf0;self.bank[0xe8]=9
  self.pending=None;self.status=0;self.deadline=0;self.enabled=True
  self.record={'scope':__doc__,'identity':'Virtual PM8038 revision0; not measured from phone','transactions':0,'recent':[],'latency_ns':5000,'irq_backend':False}
 def settle(self):
  if self.pending is None or self.clock()<self.deadline:return
  read,address,value=self.pending
  if read:self.status=(1<<27)|self.bank[address]
  elif address in (2,0xe8):self.status=1<<26
  else:self.bank[address]=value;self.status=1<<27
  self.record['transactions']+=1;self.record['recent'].append({'read':read,'address':hex(address),'value':value,'status':hex(self.status)})
  del self.record['recent'][:-64];self.pending=None
 def read(self,u,off,size,data):
  if size!=4 or off not in (0,4):raise RuntimeError('Unsupported SSBI command/status read')
  self.settle();return self.status if off==4 else 0
 def write(self,u,off,size,value,data):
  if size!=4 or off!=0 or not 0<=value<1<<32 or value&~0x017fffff:raise RuntimeError('Unsupported SSBI arbiter command')
  self.settle()
  if self.pending is not None:raise RuntimeError('SSBI command while busy')
  if not self.enabled:self.status=1<<26;return
  read=bool(value&(1<<24));address=(value>>8)&0x7fff
  if read and value&255:raise RuntimeError('SSBI read with reserved payload')
  self.status=0;self.pending=(read,address,value&255);self.deadline=self.clock()+5000
 def config_read(self,u,off,size,data):
  # Driver HAL decodes bit7 as controller kind and bits10:8+8 as address width.
  # Explicit virtual profile: arbiter-capable controller with15-bit addressing.
  if off==0 and size==4:return 0x780
  raise RuntimeError('Unimplemented SSBI configuration read '+hex(off))
 def config_write(self,u,off,size,value,data):raise RuntimeError('Unimplemented SSBI configuration write '+hex(off))
def install(g):
 u=g['u']
 for address in (CONFIG,COMMAND):
  if any(a<address+4096 and address<=b for a,b,_ in u.mem_regions()):raise ValueError('SSBI virtual window overlaps existing backing')
 m=SsbiArbiter(g['instruction_clock'].now)
 u.mmio_map(CONFIG,4096,m.config_read,None,m.config_write,None)
 u.mmio_map(COMMAND,4096,m.read,None,m.write,None)
 g['ssbi_virtual']=m;return m
