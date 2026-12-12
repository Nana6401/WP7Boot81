"""Remove a reached host milestone after explicit user authorization to continue."""
import json
from pathlib import Path
from checkpoint_codec import architectural_state,device_fingerprints
from unicorn.arm_const import UC_ARM_REG_PC
PLAN=Path(__file__).resolve().parent/'live-open-continuation.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];native=g['native_observer'];h=native.header
 if p!=dict(expected_estimate=1500000000,authorization='continue no stops'):raise ValueError('Unexpected continuation authorization plan')
 if g['kernel_instruction_estimate']!=1500000000 or h.estimate!=1500000000 or g['kernel_instruction_target']!=1500000000 or h.target!=1500000000 or h.error not in (0,1) or g.get('kernel_debug_events') or u.reg_read(UC_ARM_REG_PC)!=0x80e88f04:raise ValueError('Not the verified1.5b milestone CPU')
 before=(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'],device_fingerprints(g))
 target=(1<<63)-1
 g['kernel_instruction_target']=target;h.target=target;h.error=0;h.error_detail=0
 g['out']['instruction_target']=dict(target=target,installed_at=1500000000,reason='User explicitly requested continue no stops; no intermediate milestone',scope='Host accounting sentinel only; no CPU/RAM/device/time/count changes; pause/storage/error guards retained')
 assert before==(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'],device_fingerprints(g))
 PLAN.rename(PLAN.with_suffix('.applied.json'))
