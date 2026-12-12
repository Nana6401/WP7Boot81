"""Opt-in cold-start synthetic donor peripherals; no Lumia hardware claim."""
from qcom_timer_model import reserve_timer_page
GCC=0x00900000
BAMS=(0x12402000,0x12142000,0x12182000,0x121c2000,0x12202000)

def reserve_gcc(descriptors):
 result=descriptors
 for off in range(0,0x4000,4096):result=reserve_timer_page(result,GCC+off)
 # APCS IPC is also inside the prototype's low RAM bank. Reserve it before
 # allocation so the zero-page worker cannot clear a live peripheral window.
 from qcom_rpm_model import IPC_BASE
 result=reserve_timer_page(result,IPC_BASE)
 for item in result:
  if GCC<=item['physical_start']<GCC+0x4000:item['reason']='Synthetic donor GCC MMIO; excluded from EFI RAM allocation before boot'
  if item['physical_start']==IPC_BASE:item['reason']='Synthetic APCS IPC MMIO; excluded from EFI RAM allocation before boot'
 return result

def install(g):
 from qcom_adm_config import AdmConfig,BASE as ADM
 from qcom_bam_control import BamControl
 from qcom_rpm_model import RpmModel,BASE as RPM,IPC_BASE
 from qcom_mmcc_config import MmccConfig,BASE as MMCC
 from qcom_lcc_config import LccConfig,BASE as LCC
 from qcom_tsens import Tsens
 from donor_gcc_config import GccConfig
 u=g['u'];clock=g['instruction_clock'];gic=g['gic_model']
 if clock is None or gic is None:raise ValueError('Virtual donor profile requires shared instruction clock and GIC')
 windows=[(ADM,4096),(RPM,4096),(IPC_BASE,4096),(MMCC,4096),(LCC,4096),(GCC,0x4000),*[(b,8192) for b in BAMS]]
 for a,n in windows:
  if any(x<a+n and a<=y for x,y,_ in u.mem_regions()):raise ValueError('Peripheral window overlaps existing backing: '+hex(a))
 adm=AdmConfig();rpm=RpmModel(gic);mmcc=MmccConfig(clock.now);lcc=LccConfig()
 # Explicit virtual environment from prior donor calibration experiment. These
 # are declared ADC inputs, not measured temperature or phone register contents.
 sensor=Tsens(clock.now,0,0xff00ff00,[114,103,43,50,4,50,251,251,68,127],status_control=15)
 gcc=GccConfig(sensor)
 def gcc_read(u,o,s,d):
  if s!=4 or o&3:raise RuntimeError('Unsupported GCC width/alignment')
  return gcc.read(o)
 def gcc_write(u,o,s,v,d):
  if s!=4 or o&3:raise RuntimeError('Unsupported GCC width/alignment')
  gcc.write(o,v)
 for a,m in [(ADM,adm),(RPM,rpm),(MMCC,mmcc),(LCC,lcc)]:u.mmio_map(a,4096,m.read,None,m.write,None)
 u.mmio_map(IPC_BASE,4096,rpm.ipc_read,None,rpm.ipc_write,None)
 u.mmio_map(GCC,0x4000,gcc_read,None,gcc_write,None)
 bam={}
 for a in BAMS:
  m=BamControl();u.mmio_map(a,8192,m.read,None,m.write,None);bam[hex(a)]=m
 g.update(adm_config_model=adm,rpm_model=rpm,mmcc_model=mmcc,lcc_model=lcc,tsens_model=sensor,gcc_config_model=gcc,cold_bam_models=bam)
 g['cold_platform_record']=dict(scope=__doc__,cold_start=True,old_cpu_restored=False,peripheral_windows=[dict(base=hex(a),bytes=n) for a,n in windows],sensor_initial_state='Disabled, synthetic ADC inputs, masked thresholds; not physical measurements',adm=adm.record,rpm=rpm.record,mmcc=mmcc.record,lcc=lcc.record,gcc=gcc.record,tsens=sensor.record,bams={a:m.record for a,m in bam.items()})

def prepare_kernel(g):
 from ordinary_ram_control import install as declare_ordinary_ram
 declare_ordinary_ram(g)
 from arm_wfi_wait import WfiWait
 from compact_block_trace import apply_plan as compact
 from live_instruction_target import apply_plan as target
 g['wfi_wait']=WfiWait(g);g['out']['wfi_wait']=g['wfi_wait'].record
 g['out']['cold_virtual_platform']=g['cold_platform_record']
 compact(g,dict(plan_id='cold-compact-20261120',checkpoint_instructions=0))
 target(g,dict(expected_estimate=0,target=1750000000))
 if getattr(g['options'],'native_block_observer',False):
  import hashlib
  from pathlib import Path
  from native_block_observer import install as install_observer,retire_entry
  dll=Path(__file__).resolve().parent/'native_block_observer.dll'
  install_observer(g,hashlib.sha256(dll.read_bytes()).hexdigest());retire_entry(g)
