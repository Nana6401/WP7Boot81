"""Map only the verified unmapped SDCC1 peripheral page, preserving CPU/RAM."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R3
PLAN=Path(__file__).resolve().parent/'live-sdcc-idle.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u']
 if g['kernel_instruction_estimate']!=1455884463 or g.get('kernel_debug_events') or g.get('sdcc_idle') is not None:raise ValueError('SDCC checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x856cc29c or describe_mapping(u,u.reg_read(UC_ARM_REG_R3)+12,False,4).get('physical_address')!='0x1240000c':raise ValueError('Unexpected SDCC read')
 from qcom_sdcc_idle import SdccIdle,BASE
 if any(a<BASE+4096 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('SDCC overlaps existing backing')
 before=(architectural_state(u),g['instruction_clock'].now())
 m=SdccIdle(g['instruction_clock'].now);u.mmio_map(BASE,4096,m.read,None,m.write,None);g['sdcc_idle']=m;g['out']['sdcc_idle']=m.record
 import donor_gcc_config
 cls=importlib.reload(donor_gcc_config).GccConfig
 for name in ('read','write'):getattr(type(g['gcc_config_model']),name).__code__=getattr(cls,name).__code__
 g['out']['sdcc_idle_upgrade']=dict(fix=55,checkpoint=g['kernel_instruction_estimate'],scope=m.record['scope'],cpu_ram_and_clock_unchanged=True)
 assert before==(architectural_state(u),g['instruction_clock'].now())
 PLAN.rename(PLAN.with_suffix('.applied.json'))
