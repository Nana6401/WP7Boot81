"""Continue this probe's stopped CPU in RAM, with the existing bounded hooks.

No CPU/RAM serialization, PTE fabrication or device writes. The caller must pass
the actual hook function's globals, not a shallow copy from runpy.run_path.
"""
import time,importlib
from pathlib import Path
_previous_resume=globals().get('resume_kernel')
_previous_reload=globals().get('reload_stateless_adapters')
from unicorn import UcError
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_CPSR

def resume_kernel(g,chunks):
 if not isinstance(chunks,int) or isinstance(chunks,bool) or not 1<=chunks<=128:
  raise ValueError('Continuation must be 1..128 bounded chunks')
 if g.get('kernel_entry') is None:raise ValueError('No kernel CPU state to continue')
 if g.get('kernel_debug_events'):raise ValueError('Do not resume through a guest bugcheck/debug stop')
 from bugcheck_observer import active as active_bugcheck
 if active_bugcheck(g) is not None:raise ValueError('Guest bugcheck active; restore a pre-failure checkpoint instead of advancing the crash dump')
 u=g['u'];options=g['options'];g['stop_reason_override']=None;g['kernel_wall_started']=time.perf_counter()
 start=g['kernel_instruction_estimate'];first_chunk=len(g['kernel_chunk_progress'])
 for index in range(chunks):
  chunk_start=g['kernel_instruction_estimate']
  try:
   while True:
    remaining=options.kernel_instructions-(g['kernel_instruction_estimate']-chunk_start)
    if remaining<=0:break
    idle=g.get('wfi_wait')
    if idle is not None and idle.waiting and not idle.after_slice():break
    if g['timer_irq_request'] is None:
     pc=u.reg_read(UC_ARM_REG_PC)|int(bool(u.reg_read(UC_ARM_REG_CPSR)&32))
     if idle is not None:idle.begin_slice()
     try:u.emu_start(pc,g['ram']+0x70000,count=remaining)
     finally:
      if g.get('native_observer') is not None:g['native_observer'].sync(True)
     if g['timer_irq_request'] is None:
      if idle is None or not idle.after_slice():break
      if g['timer_irq_request'] is None:continue
    from arm_irq_entry import enter_irq
    irq=g['timer_irq_request'];g['timer_irq_request']=None
    event=enter_irq(u)
    if event is None:raise RuntimeError('IRQ became masked at a paused block boundary')
    event['irq']=irq;g['timer_irq_events'].append(event);g['irq_resume_count']+=1
   reason=g['stop_reason_override'] or 'Bounded kernel instruction probe completed'
  except (UcError,RuntimeError) as error:reason='Kernel probe: '+str(error)
  g['out']['stop_reason']=reason
  progress=dict(chunk=first_chunk+index+1,estimated_kernel_instructions=g['kernel_instruction_estimate'],irq_entries=len(g['timer_irq_events']),pc=hex(u.reg_read(UC_ARM_REG_PC)),stop=reason,live_continuation=True)
  g['kernel_chunk_progress'].append(progress)
  print('KERNEL_PROGRESS '+__import__('json').dumps(progress),flush=True)
  if reason!='Bounded kernel instruction probe completed':break
 return dict(start_estimate=start,end_estimate=g['kernel_instruction_estimate'],stop_reason=g['out']['stop_reason'],wall_seconds=time.perf_counter()-g['kernel_wall_started'])

def reload_stateless_adapters(g):
 """Reload only fault/hint/notification code; leave stateful device models intact."""
 import mmc_large_transfer_control
 mmc_large_transfer_control=importlib.reload(mmc_large_transfer_control)
 mmc_large_transfer_control.apply_plan(g)
 import bam_summary_ack_control
 bam_summary_ack_control.apply_plan(g)
 import mmc_cow_write_control
 mmc_cow_write_control=importlib.reload(mmc_cow_write_control)
 mmc_cow_write_control.apply_plan(g)
 mmc_cow_write_control.apply_order_plan(g)
 import bam_history_control
 bam_history_control=importlib.reload(bam_history_control)
 bam_history_control.apply_plan(g)
 bam_history_control.apply_write_plan(g)
 import mmc_busy_status_control
 mmc_busy_status_control.apply_plan(g)
 import mmc_multiread_control
 mmc_multiread_control.apply_plan(g)
 import sdcc_bam_read_control
 sdcc_bam_read_control=importlib.reload(sdcc_bam_read_control)
 sdcc_bam_read_control.apply_plan(g)
 sdcc_bam_read_control.apply_routing_plan(g)
 sdcc_bam_read_control.apply_event_read_plan(g)
 import sdcc_dml_control
 sdcc_dml_control=importlib.reload(sdcc_dml_control)
 sdcc_dml_control.apply_plan(g)
 sdcc_dml_control.apply_bit5_plan(g)
 import mmc_sector_read_control
 mmc_sector_read_control.apply_plan(g)
 import mmc_switch_control
 mmc_switch_control.apply_plan(g)
 import live_open_continuation
 live_open_continuation.apply_plan(g)
 names=['arm_fault_diagnostics','arm_data_abort','arm_yield_hint','debug_notifications']
 loaded={n:importlib.reload(importlib.import_module(n)) for n in names}
 for module,names_to_bind in [('arm_fault_diagnostics',['diagnose_access','describe_mapping']),('arm_data_abort',['enter_translation_abort']),('arm_yield_hint',['consume_yield']),('debug_notifications',['handle_symbol_notification'])]:
  for name in names_to_bind:g[name]=getattr(loaded[module],name)
 import live_host_limits
 if (Path(__file__).resolve().parent/'live-native-fault-budget.json').exists():live_host_limits=importlib.reload(live_host_limits)
 live_host_limits.apply_plan(g)
 if g.get('demand_ram') is not None:
  from ordinary_ram_control import install as declare_ordinary_ram
  declare_ordinary_ram(g)
 import qcom_adm_config
 qcom_adm_config.apply_plan(g)
 import qcom_bam_control
 if any((Path(__file__).resolve().parent/name).exists() for name in ['live-bam-pipe-plan.json','live-bam-fifo-plan.json']):qcom_bam_control=importlib.reload(qcom_bam_control)
 qcom_bam_control.apply_plan(g)
 if hasattr(qcom_bam_control,'apply_upgrade'):qcom_bam_control.apply_upgrade(g)
 if hasattr(qcom_bam_control,'apply_fifo_upgrade'):qcom_bam_control.apply_fifo_upgrade(g)
 import qcom_bam_instances
 qcom_bam_instances.apply_plan(g)
 import arm_wfi_wait
 if (Path(__file__).resolve().parent/'live-wfi-history-plan.json').exists():arm_wfi_wait=importlib.reload(arm_wfi_wait)
 arm_wfi_wait.apply_plan(g)
 arm_wfi_wait.apply_history_plan(g)
 import qcom_rpm_model
 if any((Path(__file__).resolve().parent/n).exists() for n in ['live-rpm-control-upgrade.json','live-rpm-consumption-plan.json','live-rpm-bit4-plan.json','live-mpm-config-plan.json']):qcom_rpm_model=importlib.reload(qcom_rpm_model)
 qcom_rpm_model.apply_plan(g)
 qcom_rpm_model.apply_upgrade(g)
 qcom_rpm_model.apply_consumption_upgrade(g)
 qcom_rpm_model.apply_control_bit4_upgrade(g)
 qcom_rpm_model.apply_mpm_plan(g)
 import gic_trigger_control
 gic_trigger_control=importlib.reload(gic_trigger_control)
 gic_trigger_control.apply_plan(g)
 import gcc_alias_control
 gcc_alias_control.apply_plan(g)
 import donor_gcc_bus
 if (Path(__file__).resolve().parent/'live-tsens-status-plan.json').exists():donor_gcc_bus=importlib.reload(donor_gcc_bus)
 donor_gcc_bus.apply_plan(g)
 donor_gcc_bus.apply_status_upgrade(g)
 import tsens_config_control
 tsens_config_control.apply_plan(g)
 import gcc_clock_query_control
 gcc_clock_query_control.apply_plan(g)
 import mmcc_maxi_config_control
 mmcc_maxi_config_control.apply_plan(g)
 import mmcc_maxi_passive_control
 mmcc_maxi_passive_control.apply_plan(g)
 import mmcc_config_extension
 if (Path(__file__).resolve().parent/'live-mmcc-config-extension.json').exists():mmcc_config_extension=importlib.reload(mmcc_config_extension)
 mmcc_config_extension.apply_plan(g)
 import mmcc_rot_clock_control
 mmcc_rot_clock_control.apply_plan(g)
 import gcc_clock_query_extension
 gcc_clock_query_extension.apply_plan(g)
 import gcc_config_extension
 gcc_config_extension.apply_plan(g)
 import mmcc_footswitch_status_control
 mmcc_footswitch_status_control.apply_plan(g)
 import gcc_disabled_pll_control
 gcc_disabled_pll_control.apply_plan(g)
 import gcc_pll_config_control
 gcc_pll_config_control.apply_plan(g)
 import gcc_pll_user_control
 gcc_pll_user_control.apply_plan(g)
 import lcc_disabled_pll_control
 lcc_disabled_pll_control.apply_plan(g)
 import gcc_pll_analog_control
 if (Path(__file__).resolve().parent/'live-gcc-pll-analog-final.json').exists():gcc_pll_analog_control=importlib.reload(gcc_pll_analog_control)
 gcc_pll_analog_control.apply_plan(g)
 import lcc_pll_output_control
 lcc_pll_output_control.apply_plan(g)
 import lcc_pll_fsm_control
 lcc_pll_fsm_control.apply_plan(g)
 import gcc_sr_pll_control
 gcc_sr_pll_control.apply_plan(g)
 import mmcc_disabled_pll_control
 mmcc_disabled_pll_control.apply_plan(g)
 import gcc_pll_vote_query_control
 gcc_pll_vote_query_control.apply_plan(g)
 import pll8_vote_control
 pll8_vote_control.apply_plan(g)
 import mmc_deselect_control
 mmc_deselect_control.apply_plan(g)
 import mmc_extcsd_control
 mmc_extcsd_control=importlib.reload(mmc_extcsd_control)
 mmc_extcsd_control.apply_plan(g)
 mmc_extcsd_control.apply_stuff_plan(g)
 import mmc_cid_control
 mmc_cid_control.apply_plan(g)
 import mmc_identification_control
 mmc_identification_control.apply_plan(g)
 import sdcc_mmc_idle_control
 sdcc_mmc_idle_control.apply_plan(g)
 import sdcc_cmd0_control
 sdcc_cmd0_control.apply_plan(g)
 import sdcc_mask_control
 sdcc_mask_control.apply_plan(g)
 import sdcc_capabilities_control
 sdcc_capabilities_control.apply_plan(g)
 import sdcc_reset_control
 sdcc_reset_control=importlib.reload(sdcc_reset_control)
 sdcc_reset_control.apply_plan(g)
 sdcc_reset_control.apply_globals_plan(g)
 import sdcc_idle_control
 sdcc_idle_control.apply_plan(g)
 import sdc_apps_control
 sdc_apps_control.apply_plan(g)
 import sdc_hclk_control
 sdc_hclk_control.apply_plan(g)
 import rpm_opaque_daytona
 rpm_opaque_daytona.apply_plan(g)
 import rpm_control_bit1
 rpm_control_bit1.apply_plan(g)
 import mmcc_mdp_control
 mmcc_mdp_control.apply_plan(g)
 import mmcc_mdp_ahb_control
 mmcc_mdp_ahb_control.apply_plan(g)
 import mmcc_mdp_axi_control
 mmcc_mdp_axi_control.apply_plan(g)
 import mmcc_mdp_lut_control
 mmcc_mdp_lut_control.apply_plan(g)
 import mmcc_vsync_control
 mmcc_vsync_control.apply_plan(g)
 import mmcc_dsi_pxo_control
 mmcc_dsi_pxo_control.apply_plan(g)
 import mmcc_dsi_ahb_control
 mmcc_dsi_ahb_control.apply_plan(g)
 import mmcc_dsi_byte_control
 mmcc_dsi_byte_control.apply_plan(g)
 import mmcc_dsi_escape_control
 mmcc_dsi_escape_control.apply_plan(g)
 import mmcc_dsi_pixel_control
 mmcc_dsi_pixel_control.apply_plan(g)
 import dsi_escape_divider_control
 dsi_escape_divider_control.apply_plan(g)
 import mdp_pxo_banks_control
 mdp_pxo_banks_control.apply_plan(g)
 import dsi_root_divider_control
 dsi_root_divider_control.apply_plan(g)
 import dsi_pixel_divider_control
 dsi_pixel_divider_control.apply_plan(g)
 import dsi_byte_divider_control
 dsi_byte_divider_control.apply_plan(g)
 import mdp_power_control
 mdp_power_control.apply_plan(g)
 import gpu_clock_control
 gpu_clock_control.apply_plan(g)
 import mdp_mnd_control
 mdp_mnd_control.apply_plan(g)
 import rot_core_control
 rot_core_control.apply_plan(g)
 import disabled_configs_control
 disabled_configs_control.apply_plan(g)
 import live_irq_budget
 live_irq_budget.apply_plan(g)
 import kernel_wait_audit
 kernel_wait_audit.apply_plan(g)
 import live_instruction_target,qcom_mmcc_config
 if (Path(__file__).resolve().parent/'live-mmcc-upgrade.json').exists():qcom_mmcc_config=importlib.reload(qcom_mmcc_config)
 live_instruction_target.apply_plan(g)
 qcom_mmcc_config.apply_plan(g)
 qcom_mmcc_config.apply_upgrade(g)
 import donor_gcc_config
 if (Path(__file__).resolve().parent/'live-sdc-hwcg-plan.json').exists():donor_gcc_config=importlib.reload(donor_gcc_config)
 donor_gcc_config.apply_plan(g)
 donor_gcc_config.apply_sdc_plan(g)
 import qcom_lcc_config
 qcom_lcc_config.apply_plan(g)
 import cold_profile_audit
 cold_profile_audit.apply_plan(g)
 import native_block_observer
 if (Path(__file__).resolve().parent/'live-entry-observer-retirement.json').exists():native_block_observer=importlib.reload(native_block_observer)
 native_block_observer.apply_plan(g)
 native_block_observer.apply_entry_retirement(g)
 import retire_alignment_observers
 retire_alignment_observers.apply_plan(g)
 import diagnostic_rpm_kick
 diagnostic_rpm_kick=importlib.reload(diagnostic_rpm_kick)
 diagnostic_rpm_kick.apply_plan(g)
 if (Path(__file__).resolve().parent/'live-block-trace-plan.json').exists():
  import compact_block_trace
  importlib.reload(compact_block_trace).apply_plan(g)
 if (Path(__file__).resolve().parent/'live-retry-cleanup-plan.json').exists():
  import legacy_retry_cleanup
  importlib.reload(legacy_retry_cleanup).apply_plan(g)
 return list(loaded)

# Preserve already-imported worker function identities during an explicit host
# module reload. The running frame finishes its old code; subsequent calls use
# this version against the same CPU namespace. No process/CPU is reconstructed.
for _name,_old in [('resume_kernel',_previous_resume),('reload_stateless_adapters',_previous_reload)]:
 if _old is not None:
  _new=globals()[_name]
  if _old.__closure__ or _new.__closure__:raise RuntimeError('Cannot hot-update closure-bearing controller')
  _old.__code__=_new.__code__;_old.__defaults__=_new.__defaults__;globals()[_name]=_old
