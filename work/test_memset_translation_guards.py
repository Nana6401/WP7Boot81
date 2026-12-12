import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from arm_data_abort import enter_translation_abort
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096)
tables,_=build_identity([(0x10000,0x50000),(0x800000,4096)],0x40000);u.mem_write(0x40000,tables);install_cpu(u,0x40000);u.mem_write(0x10000,bytes.fromhex('a3e8021000bf'));u.reg_write(UC_ARM_REG_R3,0x800ffc);u.reg_write(UC_ARM_REG_R1,0x11223344);u.reg_write(UC_ARM_REG_R12,0x55667788);events=[]
def intr(uc,n,data):
 assert n==4 and uc.reg_read(UC_ARM_REG_R3)==0x800ffc
 assert bytes(uc.mem_read(0x800ffc,4))==bytes.fromhex('44332211')
 assert enter_translation_abort(uc,n) is None
 events.append(dict(exception=n,partial_store_observed=True,writeback_not_committed=True,adapter_rejected=True));uc.emu_stop()
u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10006,count=10);assert len(events)==1
# Also reject crossing two invalid pages and misaligned multi-store starts.
first=struct.unpack('<I',u.mem_read(0x40020,4))[0];u.mem_write(first&0xfffffc00,b'\0'*4);u.cpr_write(15,0,8,7,0,0,False,0)
for address in [0x800ffc,0x800002]:
 u.reg_write(UC_ARM_REG_PC,0x10001);u.reg_write(UC_ARM_REG_R3,address);assert enter_translation_abort(u,4) is None
Path('outputs/verification/memset-store-boundary-controls.json').write_text(json.dumps(dict(passed=True,native_partial_store=events[0],invalid_cross_page_rejected=True,misaligned_rejected=True),indent=2));print('Native partial-store boundary case rejected; no ambiguous retry fabricated')
