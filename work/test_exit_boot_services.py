from pathlib import Path
import sys,runpy,io,contextlib,struct,json,zlib
sys.argv=['probe','--no-report','--phone-derived-map','--firmware-mmu','--console-input','--exit-boot-services','--instruction-budget','1']
with contextlib.redirect_stdout(io.StringIO()):ctx=runpy.run_path('work/probe_efi_entry.py')
g=ctx['code'].__globals__;u=g['u'];state=g['map_state']
from unicorn.arm_const import *
def invoke(service,a,b):
 u.reg_write(UC_ARM_REG_R0,a);u.reg_write(UC_ARM_REG_R1,b);u.reg_write(UC_ARM_REG_LR,0x1000001)
 address=next(x for x,n in g['services'].items() if n==service);g['code'](u,address,4,None)
 return u.reg_read(UC_ARM_REG_R0)
key=state.key
assert invoke('BootServices.ExitBootServices',g['handle'],key-1)==0x80000002
assert not state.exited and not g['firmware_exited']
assert invoke('BootServices.ExitBootServices',0xbad,key)==0x80000002
for address in [0x03001000,0x03003000,0x03006000,0x03010000,0x03300000]:
 owners=[state.descriptors[i] for i in range(state.count) if state.descriptors[i].physical_start<=address<state.descriptors[i].physical_start+state.descriptors[i].pages*4096]
 assert len(owners)==1 and owners[0].type in (5,6) and owners[0].attributes&0x8000000000000000
assert invoke('BootServices.ExitBootServices',g['handle'],key)==0
assert state.exited and g['firmware_exited']
for offset in [32,36,40,44,48,52,60]:assert bytes(u.mem_read(g['system']+offset,4))==bytes(4)
table=bytearray(u.mem_read(g['system'],72));expected=struct.unpack_from('<I',table,16)[0];struct.pack_into('<I',table,16,0);assert zlib.crc32(table)&0xffffffff==expected
assert invoke('RuntimeServices.GetTime',0x3019000,0)==0
count=state.count
invoke('BootServices.AllocatePages',0,2)
assert g['stop_reason_override']=='Guest used boot services after ExitBootServices'
assert state.count==count
report=dict(passed=True,stale_key_and_invalid_handle_rejected=True,runtime_tables_code_and_translation_storage_reserved=True,boot_and_console_system_table_fields_cleared=True,system_table_CRC_valid=True,runtime_clock_remains_callable=True,post_exit_boot_services_stopped=True,scope='Emulated lifecycle, not physical firmware shutdown')
Path('outputs/verification/exit-boot-services.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
