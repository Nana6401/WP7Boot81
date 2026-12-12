from pathlib import Path
import sys,struct,json
sys.path.insert(0,'work/analysis-deps');import pefile
from unicorn import *
from unicorn.arm_const import *
p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/clkregim.dll');base=p.OPTIONAL_HEADER.ImageBase;image=p.get_memory_mapped_image();results=[]
for entry in [0x1909,0x1959]:
 for value in [0,1,2,3]:
  u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(base,(len(image)+4095)&~4095);u.mem_write(base,image);u.mem_map(0x2000000,0x10000);u.mem_map(0x10000,4096)
  handle_pointer=struct.unpack('<I',p.get_data((entry&~1)+0x40,4))[0];u.mem_write(handle_pointer,struct.pack('<I',0x1234))
  observed=[]
  def trap(uc,address,size,data):
   if address==base+0x208c:
    a=[uc.reg_read(x) for x in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]];observed.append(dict(handle=hex(a[0]),ioctl=hex(a[1]),input_bytes=a[3],input_words=list(struct.unpack('<5I',uc.mem_read(a[2],20)))))
   else:assert address==base+0x2154
   uc.reg_write(UC_ARM_REG_R0,1);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
  for a in [0x208c,0x2154]:u.hook_add(UC_HOOK_CODE,trap,begin=base+a,end=base+a)
  u.reg_write(UC_ARM_REG_R0,value);u.reg_write(UC_ARM_REG_SP,0x200fff0);u.reg_write(UC_ARM_REG_LR,0x10001);u.emu_start(base+entry,0x10000,count=5000)
  assert u.reg_read(UC_ARM_REG_PC)==0x10000 and len(observed)==1
  call=observed[0];assert call['ioctl']=='0x1398' and call['input_bytes']==20 and call['input_words'][0]==(16 if entry==0x1909 else 17) and call['input_words'][2]==value
  results.append(dict(entry_rva=hex(entry),argument=value,observed=call))
report=dict(scope='Original CE UART clock wrappers executed with synthetic DeviceIoControl/cookie traps; no hardware configuration. Payload fields other than observed selector and argument remain unidentified.',results=results)
Path('outputs/driver-port/uart/legacy-clock-requests.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
