import sys,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from arm_fault_diagnostics import diagnose_access
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);tables,_=build_identity([(0x10000,0x50000),(0x801000,4096)],0x40000);u.mem_write(0x40000,tables);install_cpu(u,0x40000);events=[]
def intr(uc,n,data):
 e=diagnose_access(uc,n);events.append(e);uc.emu_stop()
u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x800001,0x800100,count=2)
assert len(events)==1 and events[0]['exception']==3 and events[0]['mapping']['kind']=='translation'
assert events[0]['mapping']['second_descriptor']=='0x0' and events[0]['access']['instruction'] is None
# A data-abort diagnostic with unreadable PC must also preserve its exception.
e=diagnose_access(u,4);assert e['exception']==4 and e['pc_mapping']['kind']=='translation' and 'instruction_read_error' in e
Path('outputs/verification/unreadable-code-diagnostic-tests.json').write_text(json.dumps(dict(passed=True,native_prefetch_abort=events[0],data_abort_fallback=e),indent=2));print('Unreadable instruction-page diagnostics preserve exception and mapping')
