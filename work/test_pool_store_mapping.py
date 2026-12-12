import sys,json,struct
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from arm_fault_diagnostics import describe_mapping,diagnose_access
from arm_data_abort import enter_translation_abort
results=[]
for kind in ['translation','valid_translation','permission','domain','access_flag']:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096);u.mem_write(0x800000,b'KEEP')
 ranges=[(0x10000,0x50000),(0x801000 if kind=='translation' else 0x800000,4096)];tables,_=build_identity(ranges,0x40000);u.mem_write(0x40000,tables);install_cpu(u,0x40000)
 first=struct.unpack('<I',u.mem_read(0x40020,4))[0];pte=first&0xfffffc00
 if kind=='permission':u.mem_write(pte,struct.pack('<I',0x800000|0x67e))
 if kind=='domain':u.mem_write(0x40020,struct.pack('<I',first|0x20))
 if kind=='access_flag':
  u.mem_write(pte,struct.pack('<I',0x800000|0x46e));s=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(s|(1<<29))&~(1<<17))
 u.mem_write(0x10000,bytes.fromhex('c6f8008000bf'));u.reg_write(UC_ARM_REG_R6,0x800000);u.reg_write(UC_ARM_REG_R8,0x12345678)
 mapping=describe_mapping(u,0x800000,True);assert mapping['kind']==kind,(kind,mapping)
 if kind=='valid_translation':
  u.reg_write(UC_ARM_REG_PC,0x10001);assert enter_translation_abort(u,4) is None
  u.emu_start(0x10001,0x10006,count=10);assert bytes(u.mem_read(0x800000,4))==bytes.fromhex('78563412')
 else:
  events=[]
  def intr(uc,number,data):
   diagnostic=diagnose_access(uc,number);events.append(diagnostic)
   assert diagnostic['mapping']['kind']==kind
   if kind!='translation':assert enter_translation_abort(uc,number) is None
   uc.emu_stop()
  u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10006,count=10);assert len(events)==1 and events[0]['exception']==4,(kind,events,bytes(u.mem_read(0x800000,4)).hex(),hex(u.cpr_read(15,0,1,0,0,0,False)))
  assert bytes(u.mem_read(0x800000,4))==b'KEEP'
 results.append(dict(kind=kind,mapping=mapping,native_store_behavior_verified=True))
Path('outputs/verification/pool-store-mapping-controls.json').write_text(json.dumps(dict(passed=True,cases=results),indent=2));print('Native store translation/permission/domain/access-flag diagnostic controls passed')
