"""Real MMU permission faults; only the guest handler changes permissions."""
import sys,struct,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu,NORMAL_WBWA
from arm_data_abort import enter_translation_abort,permission_fault
from arm_fault_diagnostics import describe_mapping
from elftools.elf.elffile import ELFFile
cases=[]
for operation in ('scalar','post','neon','neon8','neon16','neon_fixed','neonlane4'):
 for level in (1,2):
  for thumb in (False,True):
   u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096);u.mem_write(0x800000,b'\xcc'*64)
   tables,_=build_identity([(0x10000,0x50000),(0x800000,4096)],0x40000);u.mem_write(0x40000,tables)
   first=0x40020
   if level==2:
    coarse=int.from_bytes(u.mem_read(first,4),'little')&~1023;repair=coarse;readonly=0x800000|(NORMAL_WBWA&~0x230)|0x210;writable=0x800000|NORMAL_WBWA
   else:repair=first;readonly=0x808402;writable=0x800c02
   u.mem_write(repair,struct.pack('<I',readonly));install_cpu(u,0x40000)
   with open('work/cross_page_vector_'+('thumb' if thumb else 'arm')+'.o','rb') as f:u.mem_write(0x20000,ELFFile(f).get_section_by_name('.text').data())
   u.cpr_write(15,0,12,0,0,0,False,0x20000);ctl=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(ctl&~((1<<30)|(1<<13)))|(int(thumb)<<30)|(1<<29))
   u.cpr_write(15,0,1,1,2,0,False,u.cpr_read(15,0,1,1,2,0,False)|0xc00);u.cpr_write(15,0,1,0,2,0,False,0xf00000);u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
   u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x50000)
   u.reg_write(UC_ARM_REG_R0,0x800000);u.reg_write(UC_ARM_REG_R3,0x800000);u.reg_write(UC_ARM_REG_R2,0x55667788);u.reg_write(UC_ARM_REG_R4,repair);u.reg_write(UC_ARM_REG_R5,writable)
   payload=bytes(range(32))
   for i,r in enumerate((UC_ARM_REG_D0,UC_ARM_REG_D1,UC_ARM_REG_D2,UC_ARM_REG_D3)):u.reg_write(r,int.from_bytes(payload[8*i:8*i+8],'little'))
   code={'scalar':'c0f80020','post':'40f8042b','neon':'03f90d02','neon8':'03f90d07','neon16':'03f90d0a','neon_fixed':'03f90f02','neonlane4':'83f90d03'}[operation];u.mem_write(0x10000,bytes.fromhex(code))
   assert describe_mapping(u,0x800000,True,4)['kind']=='permission' and permission_fault(u,0x800000,False) is None
   events=[]
   def intr(uc,number,data):
    assert bytes(uc.mem_read(0x800000,32))==b'\xcc'*32
    assert int.from_bytes(uc.mem_read(repair,4),'little')==readonly
    event=enter_translation_abort(uc,number);assert event and event['fault_kind']=='permission';events.append(event)
   u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10004,count=100)
   assert len(events)==1 and events[0]['status']==(0x80f if level==2 else 0x80d)
   assert int.from_bytes(u.mem_read(repair,4),'little')==writable
   size=4 if operation=='neonlane4' else 8 if operation=='neon8' else 16 if operation=='neon16' else 32 if operation.startswith('neon') else 4
   expected=payload[::8] if operation=='neonlane4' else payload[:size] if operation.startswith('neon') else bytes.fromhex('88776655')
   assert bytes(u.mem_read(0x800000,size))==expected
   assert u.reg_read(UC_ARM_REG_R0)==0x800000+(4 if operation=='post' else 0)
   assert u.reg_read(UC_ARM_REG_R3)==0x800000+(size if operation in ('neon','neon8','neon16','neonlane4') else 0)
   assert u.reg_read(UC_ARM_REG_PC)==0x10004
   cases.append(dict(operation=operation,level=level,thumb_vector=thumb,status=events[0]['status']))
Path('outputs/verification/permission-abort-tests-20261207.json').write_text(json.dumps(dict(passed=True,cases=cases),indent=2))
print('PASS:',len(cases),'permission faults delivered; native guest-only PTE repair, scalar/NEON retry and writeback verified')
