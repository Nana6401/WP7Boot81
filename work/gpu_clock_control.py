"""Guarded GPU clock extension and explicit unobserved PLL2 firmware profile."""
import json,importlib,hashlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
PLAN=Path(__file__).resolve().parent/'live-gpu-clock.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model'];bank=m.pll_model
 if g['kernel_instruction_estimate']!=1417160959 or g.get('kernel_debug_events') or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0x8c value 0x1' or getattr(m,'gfx3d_clock',None) is not None:raise ValueError('GPU checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=1 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x400008c' or m.registers[0x80]!=0xff0000:raise ValueError('Unexpected GFX3D source store')
 if len(bank.record['reads'])>=128 or any(0x31c<=int(e['offset'],16)<=0x334 for e in bank.record['reads']) or any(bank.values[o] for o in (0x31c,0x320,0x324,0x328,0x32c,0x330)):raise ValueError('PLL2 profile was already observed or changed')
 root=Path(__file__).resolve().parents[1];e=json.loads((root/'outputs/verification/pll2-firmware-20261124.json').read_text())
 for k in ('clock','dal'):
  if hashlib.sha256(Path(e[k+'_file']).read_bytes()).hexdigest()!=e[k+'_sha256']:raise ValueError('PLL2 evidence changed')
 if not e['isolated_native_routines_passed'] or e['nominal_hz']!=800000000:raise ValueError('Invalid PLL2 evidence')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers),dict(bank.values))
 from mmcc_pll2 import Pll2,PARAMS
 from instruction_clock import InstructionClock
 temp=InstructionClock();end=max(row['virtual_ns'] for row in e['mode_writes']);start=g['instruction_clock'].now()-end
 temp.ns=start;bank.values.update(PARAMS);backend=Pll2(bank,temp.now)
 for row in e['mode_writes']:
  temp.ns=start+row['virtual_ns'];backend.access(0x31c,True,row['value'])
 temp.ns=g['instruction_clock'].now();assert backend.hz()==800000000;backend.clock=g['instruction_clock'].now
 bank.pll2_backend=backend;bank.record['pll2_backend']=backend.record
 bank.record['pll2_firmware_refinement']=dict(previous={hex(k):v for k,v in before[3].items() if 0x31c<=k<=0x334},scope='Explicit refinement of unobserved virtual firmware handoff inputs; original programmer/enable trace replayed into device state only; CPU/time not advanced',evidence='pll2-firmware-20261124.json')
 import qcom_mmcc_config,mmcc_disabled_pll
 updated=importlib.reload(qcom_mmcc_config);pll=importlib.reload(mmcc_disabled_pll)
 type(bank).access.__code__=pll.MmccDisabledPll.access.__code__
 held=type(m).access;held.__globals__['MASKS']=updated.MASKS;held.__globals__['READ_ONLY_CONFIG']=updated.READ_ONLY_CONFIG;held.__code__=updated.MmccConfig.access.__code__
 from mmcc_gfx3d_clock import Gfx3dClock
 m.gfx3d_clock=Gfx3dClock(m.registers,g['instruction_clock'].now,bank,g['gcc_config_model'].pll_model.vote_backend);m.record['gfx3d_clock']=m.gfx3d_clock.record
 m.record['read_only_disabled_configuration']={hex(k):v for k,v in updated.READ_ONLY_CONFIG.items()}
 assert before[:3]==(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 assert all(bank.values[k]==v for k,v in before[3].items() if not 0x31c<=k<=0x334)
 g['out']['gpu_clock_upgrade']=dict(fix=47,checkpoint=g['kernel_instruction_estimate'],scope=m.gfx3d_clock.record['scope'],refinement=bank.record['pll2_firmware_refinement'],cpu_ram_clock_and_old_nonpll_registers_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
