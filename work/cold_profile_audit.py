"""Read-only stopped-CPU allocation audit and bounded config-model extension."""
import json,importlib
from pathlib import Path
PLAN=Path(__file__).resolve().parent/'live-cold-profile-review.json'
def apply_plan(g,path=None):
 path=Path(path) if path is not None else PLAN
 if not path.exists():return
 p=json.loads(path.read_text());a=0x900000;b=a+0x4000
 if p['expected_estimate']!=g['kernel_instruction_estimate'] or g.get('kernel_debug_events') or not g.get('cold_platform_record'):raise ValueError('Cold review checkpoint mismatch')
 if g['out']['stop_reason']!='Bounded kernel instruction probe completed':raise ValueError('Cold model extension requires a clean bounded stop')
 allocations=g['page_allocations'];overlap=[hex(x) for x,n in allocations.items() if x<b and a<x+n*4096]
 if overlap:raise ValueError('GCC overlaps actual EFI allocations: '+str(overlap))
 state=g['map_state'];descriptors=[];covered=0
 for d in list(state.descriptors)[:state.count]:
  start=int(d.physical_start);end=start+int(d.pages)*4096
  if start<b and a<end:
   if d.type!=11:raise ValueError('GCC is not excluded as MMIO in actual EFI map')
   covered+=min(b,end)-max(a,start);descriptors.append(dict(start=hex(start),pages=int(d.pages),type=int(d.type)))
 if covered!=0x4000:raise ValueError('EFI map does not cover all GCC device pages')
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_CPSR
 u=g['u'];clock=g['instruction_clock'];before=(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),clock.now())
 m=g['gcc_config_model'];old_values=dict(m.values);old_sensor=dict(m.sensor.record)
 import donor_gcc_config
 module=importlib.reload(donor_gcc_config)
 for off,mask in module.MASKS.items():
  if off not in m.values:
   if off not in (0x2840,0x2860,0x2880,0x28a0) or mask!=0x40:raise ValueError('Unreviewed cold config extension')
   m.values[off]=0;m.record['configuration_masks'][hex(off)]=hex(mask)
 assert all(m.values[k]==v for k,v in old_values.items()) and m.sensor.record==old_sensor
 assert before==(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),clock.now())
 g['out']['cold_profile_review']=dict(checkpoint=g['kernel_instruction_estimate'],actual_efi_allocations_checked=len(allocations),gcc_descriptors=descriptors,gcc_coverage_bytes=covered,allocation_overlap=[],added_sdc_hwcg_offsets=['0x2840','0x2860','0x2880','0x28a0'],scope='Actual stopped EFI map and allocation audit; extend only initially disabled HWCG configuration latches; no guest memory/register/clock/IRQ writes')
 path.rename(path.with_suffix('.applied.json'))
