"""Isolated original donor DSI root configuration for source2/PXO."""
import sys,struct,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'work/analysis-deps')]
import pefile
from unicorn import *
from unicorn.arm_const import *
p=ROOT/'outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys';pe=pefile.PE(str(p));u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,(pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,pe.get_memory_mapped_image());u.mem_map(0x10000,0x30000)
values={0x4c:0,0x50:0,0x54:0};writes=[]
def rd(u,o,s,d):assert s==4 and o in values;return values[o]
def wr(u,o,s,v,d):assert s==4 and o in values;values[o]=v;writes.append(dict(offset=hex(o),value=hex(v)))
u.mmio_map(0x4000000,4096,rd,None,wr,None);u.mem_write(0x12000,struct.pack('<5I',2,1,0,0,0))
for r,v in [(UC_ARM_REG_R4,0),(UC_ARM_REG_R5,0x12000),(UC_ARM_REG_R7,0),(UC_ARM_REG_R8,0),(UC_ARM_REG_R9,0),(UC_ARM_REG_R10,0x4000000)]:u.reg_write(r,v)
u.emu_start(0x41fb8d,0x41fc34,count=200)
assert u.reg_read(UC_ARM_REG_PC)==0x41fc34 and values=={0x4c:0,0x50:0,0x54:0}
assert writes==[dict(offset='0x54',value='0x0'),dict(offset='0x50',value='0x0'),dict(offset='0x4c',value='0x0'),dict(offset='0x54',value='0x80'),dict(offset='0x54',value='0x0')]
root_writes=list(writes);values[0xb0]=0;writes.clear()
for r,v in [(UC_ARM_REG_R4,0x12000),(UC_ARM_REG_R7,0),(UC_ARM_REG_R8,0x4000000)]:u.reg_write(r,v)
u.emu_start(0x41fdec|1,0x41fe3c,count=100)
assert values[0xb0]==0 and writes==[dict(offset='0xb0',value='0x0')]
byte_writes=list(writes);values[0x11c]=0;writes.clear()
for r,v in [(UC_ARM_REG_R4,0x12000),(UC_ARM_REG_R7,0),(UC_ARM_REG_R8,0x4000000)]:u.reg_write(r,v)
u.emu_start(0x41feb9,0x41ff08,count=100)
assert values[0x11c]==0 and writes==[dict(offset='0x11c',value='0x0')]
escape_writes=list(writes);values.update({0x130:0,0x134:0,0x138:0});writes.clear()
for r,v in [(UC_ARM_REG_R4,0),(UC_ARM_REG_R5,0x12000),(UC_ARM_REG_R7,0),(UC_ARM_REG_R8,0),(UC_ARM_REG_R9,0),(UC_ARM_REG_R10,0x4000000)]:u.reg_write(r,v)
u.emu_start(0x41fcc5,0x41fd6e,count=200)
assert values[0x138]==0 and values[0x134]==0 and values[0x130]==0
assert writes==[dict(offset='0x138',value='0x0'),dict(offset='0x134',value='0x0'),dict(offset='0x130',value='0x0'),dict(offset='0x138',value='0x80'),dict(offset='0x138',value='0x0')]
pixel_writes=list(writes)
name=pe.get_data(0x4c308,32).split(b'\0')[0].decode();assert name=='cc_dsi1_clk'
result=dict(passed=True,donor_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),clock=name,source_enum=2,source='PXO',divider=1,mnd_enabled=False,original_setter_rva='0x1fb8c..0x1fc34',writes=root_writes,byte_writes=byte_writes,escape_writes=escape_writes,pixel_writes=pixel_writes,scope='Isolated original configuration encoding; does not prove saved hardware NS/MD reset values or a configured PHY. Live zero NS/MD inputs are an explicit virtual scenario.')
(ROOT/'outputs/verification/dsi-pxo-evidence-20261123.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
