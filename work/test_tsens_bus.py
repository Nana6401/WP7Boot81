import sys,struct,hashlib
sys.path.insert(0,'work/analysis-deps')
import pefile
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_tsens import Tsens,SENSOR_OFFSETS
from donor_gcc_bus import GccBus,BASE
donor=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys')

def fails(call,text):
 try:call();raise AssertionError('Expected '+text)
 except RuntimeError as e:assert text in str(e),(text,str(e))
now=[0];model=Tsens(lambda:now[0],0x04041ff9,0xff00ff00,[114]*10)
assert model.read(0x363c)==0
fails(lambda:model.read(SENSOR_OFFSETS[0]),'before conversion')
now[0]=999999;assert model.read(0x363c)==0
now[0]=1000000;assert model.read(0x363c)==0x80
for off in SENSOR_OFFSETS:assert model.read(off)==114
model.write(0x3620,0x04041ff8);assert model.read(0x363c)==0
model.write(0x3620,0x04041ff9);assert model.read(0x363c)==0
now[0]+=1000000;assert model.read(0x363c)==0x80
model.write(0x3620,0x04041ffb);assert model.read(0x363c)==0
model.write(0x3620,0x04041ff9);now[0]+=1000000;assert model.read(0x363c)==0x80
model.write(0x3620,0x04041ff1);now[0]+=1000000
fails(lambda:model.read(SENSOR_OFFSETS[0]),'disabled sensor')
for call in (lambda:model.read(0x100),lambda:model.write(0x363c,128),lambda:model.write(0x3620,1<<31),lambda:model.read(0x3621),lambda:model.read(0x3620,2)):
 try:call();raise AssertionError('Invalid TSENS operation accepted')
 except RuntimeError:pass

virtual=0xffd00000;alias=0xffe00000
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(BASE,0x4000)
pattern=bytes((i*17+5)&255 for i in range(0x4000));u.mem_write(BASE,pattern)
u.mem_write(0x11000,donor.get_data(0x131c8,0x20));read_pc=0x11008;write_pc=0x11018
tables,_=build_identity([(0x10000,0x50000),(virtual,0x4000),(alias,0x4000)],0x40000)
u.mem_write(0x40000,tables)
for start in (virtual,alias):
 for off in range(0,0x4000,4096):
  va=start+off;first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];entry=(first&~1023)+((va>>12)&255)*4;u.mem_write(entry,struct.pack('<I',(BASE+off)|0x97))
install_cpu(u,0x40000);now=[0];model=Tsens(lambda:now[0],0x04041ff9,0xff00ff00,[114]*10);bus=GccBus(u,model,virtual,read_pc,write_pc)
def load(address):
 u.reg_write(UC_ARM_REG_R0,address);u.reg_write(UC_ARM_REG_R3,0xaabbccdd);u.reg_write(UC_ARM_REG_R2,0x12345678);u.reg_write(UC_ARM_REG_SP,0x30000);u.reg_write(UC_ARM_REG_LR,0x15001)
 u.emu_start(0x11001,0x15000,count=30)
 # The original wrapper spills the loaded result into its saved volatile R2 slot.
 assert u.reg_read(UC_ARM_REG_SP)==0x30000 and u.reg_read(UC_ARM_REG_R3)==0xaabbccdd and u.reg_read(UC_ARM_REG_R2)==u.reg_read(UC_ARM_REG_R0)
 return u.reg_read(UC_ARM_REG_R0)
assert load(virtual+0x363c)==0
now[0]=1000000;assert load(virtual+0x363c)==128
for off in SENSOR_OFFSETS:assert load(virtual+off)==114
assert bytes(u.mem_read(BASE,0x4000))==pattern
# Ordinary non-overlapping RAM still uses the original accessor load.
u.mem_write(0x18000,struct.pack('<I',0x12345678));assert load(0x18000)==0x12345678
# Writes dispatch to virtual device state, not the colliding physical RAM.
u.reg_write(UC_ARM_REG_R0,virtual+0x3660);u.reg_write(UC_ARM_REG_R1,6);u.reg_write(UC_ARM_REG_LR,0x15001)
u.emu_start(write_pc|1,0x15000,count=10);assert model.status_control==6 and bytes(u.mem_read(BASE,0x4000))==pattern
assert load(virtual+0x3660)==6
fails(lambda:load(virtual+0x100),'Unmodeled GCC')
assert u.reg_read(UC_ARM_REG_PC)==read_pc and bytes(u.mem_read(BASE,0x4000))==pattern
fails(lambda:load(alias+0x363c),'outside verified')
assert bytes(u.mem_read(BASE,0x4000))==pattern
model.write(0x3624,0xff008000);assert model.threshold==0xff008000
model.write(0x3660,0)
fails(lambda:model.write(0x3624,0xff004000),'thermal IRQ backend')
assert model.threshold==0xff008000

# Native donor calibration arithmetic remains unchanged for low/high ADC values.
u.mem_write(0x12000,donor.get_data(0x3bf80,0x1a))
for slope,offset in ((37126,-3397828),(37191,-2996397)):
 for raw in (0,64,114,128,255):
  u.mem_write(0x19000,struct.pack('<I',slope));u.mem_write(0x19110,struct.pack('<i',offset))
  for reg,value in [(UC_ARM_REG_R0,raw),(UC_ARM_REG_R3,0x19000),(UC_ARM_REG_R6,0),(UC_ARM_REG_R7,0x19100),(UC_ARM_REG_R9,0x19200)]:u.reg_write(reg,value)
  u.emu_start(0x12001,0x1201a,count=20)
  actual=struct.unpack('<i',u.mem_read(0x19200,4))[0];value=slope*raw+offset;expected=(abs(value)//32768)*(1 if value>=0 else -1)
  assert actual==expected,(slope,raw,actual,expected)
print('TSENS conversion timing, enable/reset, ten channels, strict errors, native donor MMIO accessors, MMU aliases, unchanged backing RAM, ambiguity guard, and native calibration arithmetic passed')
