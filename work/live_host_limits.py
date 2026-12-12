"""Explicit checkpoint-bound host fault-budget changes; never guest patches."""
import json,hashlib
from pathlib import Path
PLAN=Path(__file__).resolve().parent/'live-native-fault-budget.json'

def apply_plan(g,plan=None):
 import mmcc_gfx_axi_control
 mmcc_gfx_axi_control=__import__('importlib').reload(mmcc_gfx_axi_control)
 mmcc_gfx_axi_control.apply_plan(g)
 import parking_page_control
 __import__('importlib').reload(parking_page_control).apply_plan(g)
 import scm_power_control
 __import__('importlib').reload(scm_power_control).apply_plan(g)
 import qcpep_wfi_control
 __import__('importlib').reload(qcpep_wfi_control).apply_plan(g)
 import qcom_prng
 __import__('importlib').reload(qcom_prng).apply_plan(g)
 import mmcc_csi_clock
 __import__('importlib').reload(mmcc_csi_clock).apply_plan(g)
 mmcc_csi_clock.apply_update(g)
 mmcc_csi_clock.apply_mnd_enable(g)
 mmcc_csi_clock.apply_timer(g)
 mmcc_csi_clock.apply_bypass_programming(g)
 mmcc_csi_clock.apply_camera(g)
 mmcc_csi_clock.apply_camera_update_pulse(g)
 mmcc_csi_clock.apply_ahb(g)
 mmcc_csi_clock.apply_misc_zero(g)
 mmcc_csi_clock.apply_misc_write(g)
 mmcc_csi_clock.apply_namespace_masks(g)
 import mmcc_camera_mux
 __import__('importlib').reload(mmcc_camera_mux).apply_plan(g)
 import ijpeg_padding_control
 __import__('importlib').reload(ijpeg_padding_control).apply_plan(g)
 import wcnss_reserved_ram
 __import__('importlib').reload(wcnss_reserved_ram).apply_plan(g)
 import qup_i2c_config
 __import__('importlib').reload(qup_i2c_config).apply_plan(g)
 qup_i2c_config.apply_clock_gated_configuration(g)
 qup_i2c_config.apply_test_disabled(g)
 import lcc_i2s_clock
 __import__('importlib').reload(lcc_i2s_clock).apply_plan(g)
 import sdc_apps_control
 __import__('importlib').reload(sdc_apps_control).apply_disable_plan(g)
 import bugcheck_observer
 __import__('importlib').reload(bugcheck_observer).apply_plan(g)
 apply_target_plan(g)
 apply_irq_plan(g)
 if plan is None:
  if not PLAN.exists():return None
  plan=json.loads(PLAN.read_text())
 if g.get('out',{}).get('host_native_fault_budget',{}).get('plan_id')==plan.get('plan_id'):return None
 old=g['options'].max_native_faults;new=plan['new_limit']
 if not isinstance(new,int) or isinstance(new,bool) or not old<new<=4096:raise ValueError('Fault budget must increase within the 4096 hard ceiling')
 if plan.get('expected_old_limit')!=old or plan.get('checkpoint_instructions')!=g['kernel_instruction_estimate']:raise ValueError('Fault-budget plan does not match retained checkpoint')
 if g['out']['stop_reason']!='Bounded translation-abort delivery limit reached':raise ValueError('Only a stopped fault-budget boundary can be extended')
 events=g['translation_abort_events']
 if len(events)!=old or g.get('kernel_debug_events'):raise ValueError('Budget boundary contains a guest debug stop or inconsistent count')
 history=g['out'].get('faults',[])
 history_sha=hashlib.sha256(json.dumps(history,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 if history and plan.get('reviewed_host_fault_history_sha256')!=history_sha:raise ValueError('Historical host faults require an exact reviewed history digest')
 if not all(e.get('fault_kind')=='translation' and e.get('native_retry',{}).get('completed') for e in events[-32:]):raise ValueError('Recent native translation outcomes must be verified before extending')
 record=dict(plan_id=plan['plan_id'],old_limit=old,new_limit=new,checkpoint_instructions=g['kernel_instruction_estimate'],recent_successful_native_retries=32,reviewed_historical_host_faults=len(history),reviewed_host_fault_history_sha256=history_sha if history else None,scope='Host diagnostic allowance only; CPU/RAM/page tables/devices unchanged')
 g['options'].max_native_faults=new;g['out']['host_native_fault_budget']=record
 print('LIVE_HOST_LIMIT '+json.dumps(record),flush=True)
 return record

def apply_irq_plan(g):
 path=PLAN.with_name('live-irq-budget.json')
 if not path.exists():return
 p=json.loads(path.read_text())
 if g['out'].get('host_irq_budget',{}).get('plan_id')==p.get('plan_id'):return
 from checkpoint_codec import architectural_state,device_fingerprints
 from collections import Counter
 if p!=dict(plan_id='irq-and-fault-16384-20261207',checkpoint=2621041874,old_irq=4096,old_fault=4096,new_limit=16384):raise ValueError('Unreviewed IRQ allowance plan')
 if g['kernel_instruction_estimate']!=p['checkpoint'] or g['out']['stop_reason']!='Bounded timer IRQ delivery limit reached' or g.get('kernel_debug_events'):raise ValueError('IRQ allowance checkpoint mismatch')
 o=g['options'];events=g['timer_irq_events'];faults=g['translation_abort_events'];ic=g['gic_model']
 if o.max_timer_irqs!=4096 or o.max_native_faults!=4096 or len(events)!=4096 or len(faults)!=3845:raise ValueError('IRQ/fault accounting mismatch')
 if not all(e.get('fault_kind')=='translation' and e.get('native_retry',{}).get('completed') for e in faults[-64:]):raise ValueError('Recent guest page repairs incomplete')
 if Counter(ic.acknowledgements)!=Counter(ic.eois) or any(ic.active):raise ValueError('Native IRQ acknowledgements/EOIs incomplete')
 if Counter(e['irq'] for e in events)!=Counter(ic.acknowledgements):raise ValueError('IRQ entries and acknowledgements disagree')
 before=(architectural_state(g['u']),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'],len(events),len(faults))
 o.max_timer_irqs=16384;o.max_native_faults=16384
 assert before==(architectural_state(g['u']),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'],len(events),len(faults))
 g['out']['host_irq_budget']=dict(p,reviewed_successful_recent_repairs=64,irq_acknowledgements_and_eois_balanced=True,scope='Finite host diagnostic allowances only; no CPU, RAM, IRQ, clock, device or count changes')
 path.rename(path.with_suffix('.applied.json'))

def apply_target_plan(g):
 path=next((PLAN.with_name(name) for name in ('live-target-3250m.json','live-target-3500m.json','live-target-3750m.json','live-target-4000m.json','live-target-4250m.json','live-target-4500m.json','live-target-4750m.json','live-target-5000m.json') if PLAN.with_name(name).exists()),None)
 if path is None:return
 p=json.loads(path.read_text());n=g['native_observer'];h=n.header
 authorized={(2978757904,3250000000):(1<<63)-1,(3182161544,3500000000):3250000000,(3500000008,3750000000):3500000000,(3381848013,4000000000):3500000000,(4000000001,4250000000):4000000000,(4250000013,4500000000):4250000000,(4500000004,4750000000):4500000000,(4750000000,5000000000):4750000000}
 pair=(p.get('expected_count'),p.get('target'))
 if pair not in authorized or set(p)!=set(('expected_count','target')):raise ValueError('Unreviewed instruction milestone')
 expected_error=1 if pair in ((3500000008,3750000000),(4000000001,4250000000),(4750000000,5000000000)) else 0
 if pair in ((4250000013,4500000000),(4500000004,4750000000)):
  restored=g['out'].get('checkpoint_restore',{})
  if restored.get('count')!=p['expected_count'] or not restored.get('fresh_process') or not restored.get('starts_paused') or g['out']['stop_reason']!='Requested estimated instruction target reached':raise ValueError('Restored milestone identity mismatch')
 if g['kernel_instruction_estimate']!=p['expected_count'] or h.estimate!=p['expected_count'] or h.target!=authorized[pair] or h.error!=expected_error or h.error_detail or g.get('kernel_debug_events'):raise ValueError('Instruction-target checkpoint mismatch')
 if expected_error and g['out']['stop_reason']!='Requested estimated instruction target reached':raise ValueError('Previous milestone stop not confirmed')
 from checkpoint_codec import architectural_state,device_fingerprints
 before=(architectural_state(g['u']),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 g['kernel_instruction_target']=p['target'];h.target=p['target'];h.error=0
 assert before==(architectural_state(g['u']),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 g['out']['instruction_target']=dict(target=p['target'],installed_at=p['expected_count'],reason='User requested continuation to the recorded estimated-instruction target',scope='Host block-accounting milestone only; count and guest state unchanged; stop at first block boundary reaching target')
 path.rename(path.with_suffix('.applied.json'))
