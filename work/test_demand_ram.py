import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');from demand_ram import DemandRam
from unicorn import *
from unicorn.arm_const import *
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('0860043108607047'));u.reg_write(UC_ARM_REG_R0,1234);u.reg_write(UC_ARM_REG_R1,0x30ffc);u.reg_write(UC_ARM_REG_LR,0x10801);ram=DemandRam([(0x30000,8192)]);u.hook_add(UC_HOOK_MEM_INVALID,lambda uc,access,address,size,value,user:ram.try_back(uc,access,address,size));u.emu_start(0x10001,0x10800,count=20)
assert u.reg_read(UC_ARM_REG_PC)==0x10800;assert struct.unpack('<I',u.mem_read(0x30ffc,4))[0]==1234 and struct.unpack('<I',u.mem_read(0x31000,4))[0]==1234;assert len(ram.pages)==2
assert not ram.try_back(u,UC_MEM_WRITE_UNMAPPED,0x0200a000,4)
assert not ram.try_back(u,UC_MEM_FETCH_UNMAPPED,0x30000,4)
assert not ram.try_back(u,UC_MEM_WRITE_PROT,0x30000,4)
v=Uc(UC_ARCH_ARM,UC_MODE_THUMB);v.mem_map(0x401000,4096);v.mem_write(0x401000,b'KEEP');bulk=DemandRam([(0x400000,0x400000)]);assert bulk.try_back(v,UC_MEM_WRITE_UNMAPPED,0x400000,4);assert bulk.try_back(v,UC_MEM_WRITE_UNMAPPED,0x402000,4);assert bytes(v.mem_read(0x401000,4))==b'KEEP';assert 0x401000 not in bulk.pages;assert bulk.mapping_calls==2
Path('outputs/driver-port/cpu-experiments/demand-ram-tests.json').write_text(json.dumps(dict(passed=True,checks=['Original guest stores resume after backing','Two-page boundary','MMIO outside advertised RAM rejected','Fetch faults not fabricated','Protection faults not bypassed']),indent=2));print('Demand RAM controls passed; no MMIO or protection bypass')
