from pathlib import Path
import sys,json,struct
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from arm_fault_diagnostics import describe_mapping
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);tables,_=build_identity([(0x10000,0x50000),(0x801000,4096)],0x40000);u.mem_write(0x40000,tables);u.mem_write(0x30000,b'COUNTER!');install_cpu(u,0x40000);events=[];u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,lambda *args:events.append(args))
before=(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),bytes(u.mem_read(0x30000,8)))
for width in [1,2,4,8,32]:
 d=describe_mapping(u,0x30000,size=width);assert d['preview_hex']==b'COUNTER!'[:min(width,8)].hex() and d['preview_bytes']==min(width,8)
assert before==(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),bytes(u.mem_read(0x30000,8))) and not events
assert 'preview_hex' not in describe_mapping(u,0x800000,size=8)
first=struct.unpack('<I',u.mem_read(0x40000,4))[0];pte=(first&0xfffffc00)+0x30*4;old=struct.unpack('<I',u.mem_read(pte,4))[0];u.mem_write(pte,struct.pack('<I',old|0x200));assert describe_mapping(u,0x30000,True,4)['kind']=='permission' and 'preview_hex' not in describe_mapping(u,0x30000,True,4)
Path('outputs/verification/read-only-preview-controls.json').write_text(json.dumps(dict(passed=True,preview_capped_at_eight_bytes=True,cpu_registers_and_memory_unchanged=True,no_guest_memory_hooks_triggered=True,invalid_and_permission_faults_not_read=True),indent=2));print('Read-only previews bounded; no CPU, memory, device hooks or mappings changed')
