"""Explicit unobserved firmware handoff refinement at the saved vote store."""
import json,importlib,hashlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-pll8-vote.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];bank=g['gcc_config_model'].pll_model
 if g['kernel_instruction_estimate']!=1387947833 or g.get('kernel_debug_events') or 'requested 0x100 at 0x34c0' not in g['out']['stop_reason']:raise ValueError('PLL8 checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x100 or debug_read(u,0x85c3a1e0,4)!=bytes.fromhex('01607047') or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x9034c0':raise ValueError('Unexpected PLL8 vote instruction')
 root=Path(__file__).resolve().parents[1];e=json.loads((root/'outputs/verification/pll8-donor-firmware-20261123.json').read_text())
 for key in ('clock','dal'):
  if hashlib.sha256(Path(e[key+'_file']).read_bytes()).hexdigest()!=e[key+'_sha256']:raise ValueError('Donor evidence changed')
 if not e['isolated_original_arm_programmer_passed'] or e['nominal_hz']!=384000000 or e['registers']!={'0x3140':0x104800,'0x3144':0x3100e,'0x3148':2,'0x314c':9,'0x3154':0xc00000}:raise ValueError('Unexpected donor PLL8 evidence')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),64),dict(bank.values))
 import gcc_disabled_pll
 updated=importlib.reload(gcc_disabled_pll)
 from qcom_pll8_vote import install_handoff,FIRMWARE_PLL8
 install_handoff(bank,g['instruction_clock'].now)
 for name in ('read','write'):getattr(type(bank),name).__code__=getattr(updated.DisabledPllBank,name).__code__
 assert before[:3]==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),64))
 assert all(bank.values[k]==v for k,v in before[3].items() if k not in FIRMWARE_PLL8)
 g['out']['pll8_vote_upgrade']=dict(fix=28,checkpoint=g['kernel_instruction_estimate'],scope=bank.vote_backend.record['scope'],cpu_ram_clock_unchanged=True,changed_unobserved_device_inputs=bank.record['pll8_firmware_handoff'])
 PLAN.rename(PLAN.with_suffix('.applied.json'))
