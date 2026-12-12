from pathlib import Path
import sys,runpy,contextlib,io,struct,json,tempfile
root=Path.cwd();sys.argv=['probe','--no-report','--phone-derived-map','--console-input','--donor-storage','--host-rng','--emulated-nvram','--instruction-budget','1']
with contextlib.redirect_stdout(io.StringIO()):ctx=runpy.run_path('work/probe_efi_entry.py')
g=ctx['code'].__globals__;u=g['u'];g['nvram']={};g['nvram_file']=root/'work/test-only-nvram.json'
from unicorn.arm_const import *
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
def invoke(service,args,extra=()):
 for reg,value in zip(regs,args):u.reg_write(reg,value)
 u.reg_write(UC_ARM_REG_SP,0x31f0000);u.reg_write(UC_ARM_REG_LR,0x1000001)
 if extra:u.mem_write(0x31f0000,struct.pack('<'+'I'*len(extra),*extra))
 address=next(a for a,n in g['services'].items() if n==service);g['code'](u,address,4,None)
 return u.reg_read(UC_ARM_REG_R0)
rng=g['rng_protocol'];size=0x3019000;buf=0x3019100;name=0x3019200;guid=0x3019300;attrs=0x3019400
u.mem_write(size,struct.pack('<I',0));assert invoke('RNG.GetInfo',[rng,size,0,0])==0x80000005
assert struct.unpack('<I',u.mem_read(size,4))[0]==16
assert invoke('RNG.GetInfo',[rng,size,buf,0])==0
assert bytes(u.mem_read(buf,16))==g['host_rng_algorithm']
assert invoke('RNG.GetRNG',[rng,0,0,buf])==0x80000002
assert invoke('RNG.GetRNG',[rng,0,32,buf])==0
first=bytes(u.mem_read(buf,32));assert invoke('RNG.GetRNG',[rng,0,32,buf])==0
assert bytes(u.mem_read(buf,32))!=first
u.mem_write(name,'ProbeTest\0'.encode('utf-16-le'));u.mem_write(guid,bytes(16));u.mem_write(buf,b'payload')
assert invoke('RuntimeServices.SetVariable',[name,guid,7,7],[buf])==0
u.mem_write(size,struct.pack('<I',0));assert invoke('RuntimeServices.GetVariable',[name,guid,attrs,size],[0])==0x80000005
assert struct.unpack('<I',u.mem_read(size,4))[0]==7
assert invoke('RuntimeServices.GetVariable',[name,guid,attrs,size],[buf+64])==0
assert bytes(u.mem_read(buf+64,7))==b'payload'
assert invoke('RuntimeServices.SetVariable',[name,guid,3,7],[buf])==0x80000002
assert invoke('RuntimeServices.SetVariable',[name,guid,0x27,7],[buf])==0x80000003
assert invoke('RuntimeServices.SetVariable',[name,guid,7,0],[0])==0
assert invoke('RuntimeServices.GetVariable',[name,guid,attrs,size],[buf])==0x8000000e
# Sector ABI and write-protection: the donor image is never opened writable.
assert invoke('BlockIO.ReadBlocks',[g['block_io'],1,0,0],[512,buf+512])==0
assert bytes(u.mem_read(buf+512,512))==(root/'work/lumia520-partitions/20.EFIESP.fat').read_bytes()[:512]
assert invoke('BlockIO.ReadBlocks',[g['block_io'],2,0,0],[512,buf+512])==0x8000000d
assert invoke('BlockIO.ReadBlocks',[g['block_io'],1,0,0],[513,buf+512])==0x80000004
assert invoke('BlockIO.WriteBlocks',[g['block_io'],1,0,0],[512,buf+512])==0x80000008
report=dict(passed=True,rng_size_negotiation_and_host_entropy=True,variable_roundtrip_size_attributes_deletion=True,unsupported_authenticated_variables_rejected=True,block_read_abi_media_id_size_and_write_protection=True,scope='Offline adapters only; no Lumia hardware validation')
(root/'outputs/verification/firmware-adapters.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
