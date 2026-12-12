from pathlib import Path
import sys,uuid,json
sys.path.insert(0,'work');sys.path.insert(0,'work/analysis-deps')
from live_probe_worker import boot_namespace,report_basename
from live_kernel_runtime import resume_kernel,reload_stateless_adapters
from unicorn.arm_const import *
root=Path.cwd();name='live-native-control-'+uuid.uuid4().hex+'.json';g=boot_namespace(root/'work/test_live_probe_fixture.py',['--report-name',name]);u=g['u'];assert g['kernel_instruction_estimate']==20 and u.reg_read(UC_ARM_REG_R0)==10
result=resume_kernel(g,2);assert result['end_estimate']==20020 and u.reg_read(UC_ARM_REG_R0)==10010 and bytes(u.mem_read(0x10080,4))==b'KEEP'
before=(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),u.reg_read(UC_ARM_REG_R0));reload_stateless_adapters(g);assert before==(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),u.reg_read(UC_ARM_REG_R0))
for name_invalid in ['../escape.json','x:stream.json','C:\\escape.json','not-json.txt']:
 try:report_basename(name_invalid)
 except ValueError:pass
 else:raise AssertionError(name_invalid)
g['kernel_debug_events'].append({'kind':'fixture bugcheck'})
try:resume_kernel(g,1)
except ValueError:pass
else:raise AssertionError('Guest bugcheck was ignored')
(root/'outputs/bootloader/analysis'/name).unlink()
(root/'outputs/verification/live-kernel-runtime-tests.json').write_text(json.dumps(dict(passed=True,native_instructions_after_resume=20020,register_and_ram_retained=True,actual_hook_globals_used=True,reload_did_not_reset_cpu=True,bugcheck_resume_rejected=True,invalid_report_paths_rejected=True),indent=2));print('Live native CPU state, RAM and accounting preserved across continuation/reload')
