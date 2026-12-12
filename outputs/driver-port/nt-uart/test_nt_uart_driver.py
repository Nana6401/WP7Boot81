"""Execute the linked ARMNT driver with synthetic NT API/resource fixtures. No device access."""
import sys,struct,json,hashlib
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE,UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
p=Path('outputs/driver-port/nt-uart/l800uart.sys');pe=pefile.PE(str(p));base=pe.OPTIONAL_HEADER.ImageBase
assert pe.FILE_HEADER.Machine==0x1c4 and pe.OPTIONAL_HEADER.Subsystem==1
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(base,(pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(base,pe.get_memory_mapped_image())
u.mem_map(0x1000000,0x40000);u.mem_map(0x2000000,0x10000);u.mem_map(0x3000000,0x10000)
def rd(a):return struct.unpack('<I',u.mem_read(a,4))[0]
def wr(a,v):u.mem_write(a,struct.pack('<I',v&0xffffffff))
abi_export=next(e for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name==b'L800Abi');abi=list(struct.unpack('<29I',u.mem_read(base+abi_export.address,116)))
driver=0x1000000;extension=0x1001000;device=0x1002000;ext=0x1003000;lower=0x1004000;irp=0x1005000;stack=0x1006100;buf=0x1007000;resources=0x1008000;mmio=0x3000000;stop=0x200f000
wr(driver+abi[6],extension);wr(device+abi[5],ext)
traps={};calls=[];writes=[];fail_api={}
def arg(n):return u.reg_read([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][n]) if n<4 else rd(u.reg_read(UC_ARM_REG_SP)+(n-4)*4)
def hook(uc,address,size,user):
 if address==stop:uc.emu_stop();return
 if address not in traps:return
 name=traps[address];a=[arg(i) for i in range(7)];calls.append((name,a));result=fail_api.get(name,0)
 if name=='IoCreateDevice' and not result:wr(a[6],device)
 elif name=='IoAttachDeviceToDeviceStack':result=lower
 elif name=='IoRegisterDeviceInterface' and not result:
  uc.mem_write(a[3],struct.pack('<HHI',4,6,0x1009000))
 elif name=='MmMapIoSpace':result=mmio
 elif name in ('IofCallDriver','PoCallDriver'):wr(a[1]+abi[8],0)
 elif name=='memcpy':uc.mem_write(a[0],bytes(uc.mem_read(a[1],a[2])));result=a[0]
 uc.reg_write(UC_ARM_REG_R0,result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
for dll in pe.DIRECTORY_ENTRY_IMPORT:
 assert dll.dll.lower()==b'ntoskrnl.exe'
 for imp in dll.imports:
  assert imp.name
  target=0x2000000+len(traps)*4;traps[target]=imp.name.decode();wr(imp.address,target|1)
u.hook_add(UC_HOOK_CODE,hook)
u.hook_add(UC_HOOK_MEM_WRITE,lambda uc,access,address,size,value,user:writes.append((address-mmio,size,value)),begin=mmio,end=mmio+0xff)
def run(addr,*args):
 sp=0x103f000;u.reg_write(UC_ARM_REG_SP,sp);u.reg_write(UC_ARM_REG_LR,stop|1)
 for i,v in enumerate(args):
  if i<4:u.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],v)
  else:wr(sp+(i-4)*4,v)
 try:u.emu_start(addr|1,0,count=2000000)
 except Exception:
  from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
  pc=u.reg_read(UC_ARM_REG_PC);print(hex(pc),[(i.mnemonic,i.op_str) for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(bytes(u.mem_read(pc,16)),pc)]);raise
 assert u.reg_read(UC_ARM_REG_PC)==stop,'driver did not return within instruction bound'
 return u.reg_read(UC_ARM_REG_R0)
def request(major,minor=0,code=0,mode=0,length=0):
 u.mem_write(irp,bytes(abi[2]));u.mem_write(stack-abi[3],bytes(abi[3]*2));wr(irp+abi[9],stack);wr(irp+abi[10],buf)
 u.mem_write(irp+abi[11],bytes([mode]));u.mem_write(stack,bytes([major,minor]));wr(stack+abi[14],code)
 wr(stack+abi[15],length);wr(stack+abi[16],length)
 return driver+0x38+major*4
checks=[]
def check(name,condition):assert condition,name;checks.append(name)
check('DriverEntry success',run(base+pe.OPTIONAL_HEADER.AddressOfEntryPoint,driver,0)==0)
check('AddDevice success',run(rd(extension+abi[7]),driver,lower)==0)
check('extension points to lower device',rd(ext+abi[21])==lower)
d=request(4,length=3);check('unstarted write rejected',run(rd(d),device,irp)==0xc00000a3);check('no MMIO before preparation',not writes)
# A translated resource with two full descriptors: first empty, second UART.
u.mem_write(resources,bytes(256));wr(resources,2);partial=resources+abi[25];wr(partial+4,0);full2=partial+8;partial2=full2+8;wr(partial2+4,1);desc=partial2+8
u.mem_write(desc,b'\x03');wr(desc+abi[27],0xa3300000);wr(desc+abi[27]+4,0);wr(desc+abi[28],0x100)
wr(desc+abi[27],0xa3200000)
d=request(0x1b,0);wr(stack+abi[13]+4,resources)
check('wrong UART resource rejected',run(rd(d),device,irp)==0xc0000182)
check('invalid resources never mapped',not any(n=='MmMapIoSpace' for n,a in calls))
wr(desc+abi[27],0xa3300000)
d=request(0x1b,0);wr(stack+abi[13]+4,resources)
check('PnP start with variable-sized resource list',run(rd(d),device,irp)==0)
check('started but disarmed',u.mem_read(ext+abi[18],1)==b'\x01' and u.mem_read(ext+abi[19],1)==b'\x00')
check('start does not write hardware',not writes)
mapargs=next(a for n,a in calls if n=='MmMapIoSpace');check('only UART window mapped uncached',mapargs[:4]==[0xa3300000,0,0x100,0])
prepare=0x22a000;statuscode=0x226004
u.mem_write(buf,struct.pack('<III',1,1,7));d=request(0xe,code=prepare,mode=1,length=12)
check('user preparation rejected',run(rd(d),device,irp)==0xc0000022)
# Emulated clock/pin/ownership confirmations only; no physical backend is claimed.
for mock_confirmations in range(7):
 u.mem_write(buf,struct.pack('<III',1,1,mock_confirmations));d=request(0xe,code=prepare,length=12)
 check('mock clock/pin/ownership mask %d rejected'%mock_confirmations,run(rd(d),device,irp)==0xc000000d)
 check('incomplete mock preparation stays disarmed %d'%mock_confirmations,u.mem_read(ext+abi[19],1)==b'\x00')
u.mem_write(buf,struct.pack('<III',1,1,7))
wr(mmio+4,0x34);wr(mmio+8,0xc)
d=request(0xe,code=prepare,length=12);check('trusted preparation accepted',run(rd(d),device,irp)==0)
u.mem_write(buf,b'ABCDE');d=request(4,length=5);wr(stack+abi[13],5)
check('compiled driver write success',run(rd(d),device,irp)==0)
check('write reports five enqueued bytes',rd(irp+abi[8]+4)==5)
check('FIFO packs two words',[(o,v) for o,s,v in writes if o==0x70]==[(0x70,0x44434241),(0x70,0x45)])
wr(mmio+8,0);wr(mmio+0x14,0);d=request(4,length=1);wr(stack+abi[13],1)
check('bounded timeout',run(rd(d),device,irp)==0xc00000b5);check('timeout disarms',u.mem_read(ext+abi[19],1)==b'\x00')
wr(mmio+8,0xc);u.mem_write(buf,struct.pack('<III',1,1,7));d=request(0xe,code=prepare,length=12)
check('explicit recovery preparation',run(rd(d),device,irp)==0)
d=request(0x16,2);wr(stack+abi[13]+4,1);wr(stack+abi[13]+8,4)
check('power down forwarded',run(rd(d),device,irp)==0)
check('power down disarms',u.mem_read(ext+abi[19],1)==b'\x00')
d=request(0x1b,4);check('stop forwarded',run(rd(d),device,irp)==0)
check('stop clears mapping and started',rd(ext+abi[20])==0 and u.mem_read(ext+abi[18],1)==b'\x00')
d=request(0x1b,2);check('remove succeeds',run(rd(d),device,irp)==0)
check('remove unmaps and deletes',any(n=='MmUnmapIoSpace' for n,a in calls) and any(n=='IoDeleteDevice' for n,a in calls))
report=dict(scope='Synthetic NT API fixtures executing actual linked ARMNT driver; no real NT kernel or hardware validation',passed=checks,abi=abi,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),imports=sorted(traps.values()))
Path('outputs/driver-port/nt-uart/compiled-driver-tests.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

