"""Apply an exact reviewed source-mask delta at a verified stopped MMIO access."""
import json,importlib,hashlib,inspect
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-mmcc-config-extension.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];m=g.get('mmcc_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or g['out']['stop_reason']!=p['stop']:raise ValueError('MMCC extension checkpoint/stop mismatch')
 pc=u.reg_read(UC_ARM_REG_PC);address=u.reg_read(UC_ARM_REG_R0);write=p['write'];offset=int(p['offset'],16)
 if pc!=int(p['pc'],16) or debug_read(u,pc,2)!=bytes.fromhex('0160' if write else '0368'):raise ValueError('MMCC pending instruction mismatch')
 if describe_mapping(u,address,write,4).get('physical_address')!=hex(0x4000000+offset):raise ValueError('MMCC physical mapping mismatch')
 source=Path(__file__).resolve().parent/'qcom_mmcc_config.py'
 if hashlib.sha256(source.read_bytes()).hexdigest()!=p['source_sha256']:raise ValueError('Unreviewed MMCC source')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers),list(m.record['errors']))
 import qcom_mmcc_config
 old=dict(type(m).access.__globals__['MASKS']);new=importlib.reload(qcom_mmcc_config)
 delta={hex(k):[old.get(k),new.MASKS.get(k)] for k in old.keys()|new.MASKS.keys() if old.get(k)!=new.MASKS.get(k)}
 if delta!=p['changes'] or any(v[1] is None for v in delta.values()):raise ValueError('Unexpected MMCC source-mask delta')
 held=type(m).access;updated=new.MmccConfig.access
 if held.__closure__ or updated.__closure__ or inspect.signature(held)!=inspect.signature(updated):raise ValueError('MMCC extension ABI mismatch')
 held.__globals__['MASKS']=new.MASKS
 if hasattr(new,'READ_ONLY_CONFIG'):held.__globals__['READ_ONLY_CONFIG']=new.READ_ONLY_CONFIG
 held.__code__=updated.__code__;held.__defaults__=updated.__defaults__
 for off in new.MASKS:m.registers.setdefault(off,0)
 m.record['configuration_masks']={hex(k):hex(v) for k,v in new.MASKS.items()}
 if hasattr(new,'READ_ONLY_CONFIG'):m.record['read_only_disabled_configuration']={hex(k):v for k,v in new.READ_ONLY_CONFIG.items()}
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),{k:m.registers[k] for k in before[3]},list(m.record['errors']))
 g['out'].setdefault('mmcc_configuration_extensions',[]).append(dict(fix=p['fix'],checkpoint=g['kernel_instruction_estimate'],changes=delta,source_sha256=p['source_sha256'],cpu_ram_clock_and_existing_device_state_unchanged=True,scope=p['scope']))
 PLAN.rename(PLAN.with_name('live-mmcc-config-extension.fix'+str(p['fix'])+'.applied.json'))
