import sys,tempfile,json
from types import FunctionType
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from instruction_clock import InstructionClock
from retry_hook_lifecycle import enable_retry_retirement
from legacy_retry_cleanup import expected_code
from retire_alignment_observers import apply_plan
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('0130fde7'))
alignment=dict(fault_pc='0x10020',fault_kind='alignment',status=1,expected_resume='guest exception dispatch; no original-instruction retry required',access={'exclusive':True},native_retry={'attempts':0,'completed':False})
pending=dict(fault_pc='0x10040',fault_kind='translation',status=7,access={'exclusive':False},native_retry={'attempts':0,'completed':False})
g=dict(u=u,kernel_instruction_estimate=100,kernel_debug_events=[],instruction_clock=InstructionClock(),translation_abort_events=[alignment,pending],out=dict(stop_reason='Bounded kernel instruction probe completed',live_continuation=dict(history=[dict(operation='resume',report_name='fixture')])) )
callback=FunctionType(expected_code(),g,'watch_retry');callback.__qualname__='kernel_exception.<locals>.watch_retry'
enable_retry_retirement(u)
for e in [alignment,pending]:u.hook_add(UC_HOOK_CODE,callback,e,begin=int(e['fault_pc'],16),end=int(e['fault_pc'],16)+4)
foreign=u.hook_add(UC_HOOK_CODE,lambda uc,a,s,d:None,begin=0x10060,end=0x10060)
before=(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_R0),bytes(u.mem_read(0x10000,4096)))
with tempfile.TemporaryDirectory(dir='work',prefix='alignment-retirement-test-') as directory:
 path=Path(directory)/'plan.json';path.write_text(json.dumps(dict(expected_resume_report='fixture')));apply_plan(g,path)
 assert len(u._callbacks)==2 and foreign in u._callbacks and u._owned_retry_retirement['active']==1
 assert alignment['native_retry']['observer_retired'] and not alignment['native_retry']['completed'] and 'observer_retired' not in pending['native_retry']
 assert before==(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_R0),bytes(u.mem_read(0x10000,4096)))
 u.emu_start(0x10001,0x10800,count=1000);assert u.reg_read(UC_ARM_REG_R0)==500
print('PASS: exact alignment diagnostics retired; pending/foreign hooks, CPU, RAM, clock and fault outcome preserved')
