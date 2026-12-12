import sys,json,struct
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
from unicorn import *
from unicorn.arm_const import *
plan=json.loads(Path('outputs/driver-port/cpu-experiments/debug-disabled-plan.json').read_text());p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');base=p.OPTIONAL_HEADER.ImageBase;image=p.get_memory_mapped_image();checks=[]
for site in plan['sites']:
 for offset in [0,0x13,0xfff]:
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(base,(len(image)+4095)&~4095);u.mem_write(base,image);u.mem_map(0x10000,0x10000);u.mem_write(0x10000,b'\xa5'*0x1000)
  u.cpr_write(15,0,13,0,4,0,False,0x10000+offset);rva=int(site['rva'],16);code=bytes.fromhex(plan['replacement']);assert p.get_data(rva,len(code)).hex()==site['original'];u.mem_write(base+rva,code)
  preserved=[UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11]
  for i,r in enumerate(preserved):u.reg_write(r,0xabc000+i)
  u.reg_write(UC_ARM_REG_SP,0x1f000);u.reg_write(UC_ARM_REG_LR,0x18001);u.emu_start((base+rva)|1,0x18000,count=20)
  assert u.reg_read(UC_ARM_REG_PC)==0x18000 and u.reg_read(UC_ARM_REG_SP)==0x1f000
  assert [u.reg_read(r) for r in preserved]==[0xabc000+i for i in range(8)]
  expected=bytearray(b'\xa5'*4096);expected[0xa90:0xa98]=bytes(8);assert bytes(u.mem_read(0x10000,4096))==expected
  checks.append(dict(site=site['rva'],thread_pointer_low_bits=hex(offset),zero_counts=True,preserved_callee_registers_and_stack=True,no_other_per_cpu_writes=True))
Path('outputs/driver-port/cpu-experiments/debug-disabled-tests.json').write_text(json.dumps(dict(passed=True,scope='Six compiled Thumb fallback executions with synthetic per-CPU memory; not real NT/hardware validation',cases=checks),indent=2));print('Six debug fallback controls passed')
