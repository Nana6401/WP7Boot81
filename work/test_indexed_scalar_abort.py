"""Compare decoded indexed stores/loads with real guest abort repair and retry."""
import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from arm_fault_diagnostics import decode_access
from arm_data_abort import enter_translation_abort
from elftools.elf.elffile import ELFFile
cases=0
for write in (False,True):
 for pre in (False,True):
  for positive,writeback,size in [(v,True,n) for v in (False,True) for n in (1,2,4)]+([(False,False,n) for n in (1,2,4)] if pre else []):
   for thumb in (False,True):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096);u.mem_write(0x800000,bytes.fromhex('44332211'))
    tables,_=build_identity([(0x10000,0x50000)],0x40000);u.mem_write(0x40000,tables)
    with open('work/abort_vector_'+('thumb' if thumb else 'arm')+'.o','rb') as f:u.mem_write(0x20000,ELFFile(f).get_section_by_name('.text').data())
    install_cpu(u,0x40000);u.cpr_write(15,0,12,0,0,0,False,0x20000);ctl=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(ctl&~((1<<30)|(1<<13)))|(int(thumb)<<30))
    u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x50000)
    delta=(9 if size==1 else 4)*(1 if positive else -1);base=0x800000-delta if pre else 0x800000;after=(base+delta)&0xffffffff
    first=({1:0xf800,2:0xf820,4:0xf840} if write else {1:0xf810,2:0xf830,4:0xf850})[size];second=0x2000|0x800|(0x100 if writeback else 0)|(0x400 if pre else 0)|(0x200 if positive else 0)|abs(delta)
    u.mem_write(0x10000,struct.pack('<HH',first,second));u.reg_write(UC_ARM_REG_R0,base);u.reg_write(UC_ARM_REG_R2,0x55667788 if write else 0);u.reg_write(UC_ARM_REG_PC,0x10001)
    decoded=decode_access(u);assert decoded['address']=='0x800000' and decoded['writeback']==writeback and decoded['expected_base_after']==hex(after if writeback else base)
    events=[]
    def intr(uc,number,data):
     assert uc.reg_read(UC_ARM_REG_R0)==base,'Writeback occurred before the aborted access completed'
     event=enter_translation_abort(uc,number);assert event is not None;events.append(event)
    u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10004,count=100)
    assert len(events)==1 and u.reg_read(UC_ARM_REG_R0)==(after if writeback else base) and u.reg_read(UC_ARM_REG_PC)==0x10004
    if write:assert bytes(u.mem_read(0x800000,size))==bytes.fromhex('88776655')[:size]
    else:assert u.reg_read(UC_ARM_REG_R2)==(0x11223344&((1<<(size*8))-1))
    cases+=1
# Unprivileged, undefined and unpredictable aliases must remain rejected.
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.reg_write(UC_ARM_REG_PC,0x10001)
for second in (0x2e04,0x2804,0x0b04):
 u.mem_write(0x10000,struct.pack('<HH',0xf840,second));assert decode_access(u) is None
print('PASS:',cases,'native indexed load/store abort repairs and exact writeback; alias guards retained')
