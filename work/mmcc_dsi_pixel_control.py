"""Install a declared PXO-only DSI input profile and bounded native gate."""
import json,importlib,hashlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-dsi-pixel-pxo.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=1417121938 or g.get('kernel_debug_events') or getattr(m,'dsi_pixel_clock',None) is not None or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0x130 value 0xff0004':raise ValueError('DSI checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0xff0004 or debug_read(u,0x85c3a1e0,4)!=bytes.fromhex('01607047') or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000130' or m.registers[0x130]!=0xff0000 or any(o in m.registers for o in [0x134,0x138]):raise ValueError('Unexpected DSI access/profile')
 root=Path(__file__).resolve().parents[1];e=json.loads((root/'outputs/verification/dsi-pxo-evidence-20261123.json').read_text())
 if not e['passed'] or hashlib.sha256((root/'outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys').read_bytes()).hexdigest()!=e['donor_sha256']:raise ValueError('DSI native evidence mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers))
 import qcom_mmcc_config
 updated=importlib.reload(qcom_mmcc_config)
 held=type(m).access;held.__globals__['MASKS']=updated.MASKS;held.__globals__['READ_ONLY_CONFIG']=updated.READ_ONLY_CONFIG;held.__code__=updated.MmccConfig.access.__code__
 m.registers.update({0x134:0,0x138:0})
 from mmcc_dsi_pixel_pxo_clock import DsiPixelPxoClock
 m.dsi_pixel_clock=DsiPixelPxoClock(m.registers,g['instruction_clock'].now);m.record['dsi_pixel_clock']=m.dsi_pixel_clock.record
 m.record['read_only_disabled_configuration']={hex(k):v for k,v in updated.READ_ONLY_CONFIG.items()}
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),{k:m.registers[k] for k in before[3]})
 g['out']['dsi_pixel_upgrade']=dict(fix=39,checkpoint=g['kernel_instruction_estimate'],scope=m.dsi_pixel_clock.record['scope'],new_virtual_inputs={'NS0x138':0,'MD0x134':0},cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
