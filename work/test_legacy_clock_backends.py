from pathlib import Path
import sys,struct,json
sys.path.insert(0,'work/analysis-deps');import pefile
from unicorn import *
from unicorn.arm_const import *
p=pefile.PE('outputs/extracted/lumia800-xip/fs/Windows/clkregim_drv.dll');base=p.OPTIONAL_HEADER.ImageBase;image=p.get_memory_mapped_image();results=[]
for selector,clock,remote in [(16,0x54,0xf2ec),(17,0x55,0xf3c4)]:
 for backend in ['local','remote','unsupported']:
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(base,(len(image)+4095)&~4095);u.mem_write(base,image);u.mem_map(0x2000000,0x10000);u.mem_map(0x10000,4096)
  context=struct.unpack('<I',p.get_data(0x2128,4))[0];profileptr=struct.unpack('<I',p.get_data(0x6f6c,4))[0]
  assert profileptr==context+0x17c
  def wr(a,v):u.mem_write(a,struct.pack('<I',v))
  profile=0x2000000;payload=0x2004000;wr(profileptr,profile);wr(profile+0x28e4,0 if backend=='remote' else 1);wr(profile+0x28e8+clock*4,2 if backend=='unsupported' else 0)
  wr(payload,selector);wr(payload+8,3);observed=[]
  def trap(uc,address,size,data):
   if address==base+0x6474:observed.append(dict(kind='local',clock_id=uc.reg_read(UC_ARM_REG_R0),table_pointer=hex(uc.reg_read(UC_ARM_REG_R1)),table_offset=hex(uc.reg_read(UC_ARM_REG_R1)-profile),argument_r2=uc.reg_read(UC_ARM_REG_R2)))
   else:observed.append(dict(kind='remote',entry_rva=hex(remote),selection=uc.reg_read(UC_ARM_REG_R0)))
   uc.emu_stop()
  for point in [0x6474,remote]:u.hook_add(UC_HOOK_CODE,trap,begin=base+point,end=base+point)
  for reg,value in [(UC_ARM_REG_R0,0),(UC_ARM_REG_R1,0),(UC_ARM_REG_R2,payload),(UC_ARM_REG_R3,selector),(UC_ARM_REG_SP,0x200fff0),(UC_ARM_REG_LR,0x10001)]:u.reg_write(reg,value)
  u.emu_start(base+0x1981,0x10000,count=5000)
  if backend=='unsupported':assert not observed and u.reg_read(UC_ARM_REG_PC)==0x10000
  else:assert len(observed)==1 and observed[0]['kind']==backend
  if backend=='local':assert observed[0]['clock_id']==clock and observed[0]['table_offset']==hex((0x11e+3)*28)
  results.append(dict(selector=selector,profile_fixture=backend,observed=observed))
report=dict(scope='Original CE clock dispatcher and backend selection executed against explicit synthetic chipset profiles; local programming and remote RPC are stopped before execution. This does not identify the phone runtime chipset profile.',cases=results)
Path('outputs/driver-port/uart/legacy-clock-backends.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
