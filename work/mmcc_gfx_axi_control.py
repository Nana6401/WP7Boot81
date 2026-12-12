"""Install the bounded8930 AXI gate at the pending native enable store."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state,device_fingerprints
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
PLAN=Path(__file__).with_name('live-mmcc-gfx-axi.json')
def apply_plan(g):
 apply_outbound_ipc_4250m(g)
 apply_sdcc2_empty_4250m(g)
 apply_qup3_12_reset_4250m(g)
 apply_qup9_read_settle_4250m(g)
 apply_qup9_reset_4250m(g)
 apply_vfe_capability_4250m(g)
 apply_iommu_translation_4250m(g)
 apply_debug_notification_budget_4250m(g)
 apply_multimedia_reset_lines_4b(g)
 apply_rot_vdc_power_4b(g)
 apply_gfx3d_power_4b(g)
 apply_vcodec_ahb_4b(g)
 apply_vcodec_core_4b(g)
 apply_gfx3d_ahb_4b(g)
 apply_l2_hfpll_status(g)
 apply_l2_donor_droop(g)
 apply_l2_analog_bit4(g)
 apply_l2_hfpll(g)
 apply_l2_aux_selection(g)
 apply_4b_bam_before_use(g)
 finish_4b_replay_platform(g)
 apply_4b_replay_platform(g)
 apply_initialized_smem_heap(g)
 apply_vpe_power(g)
 apply_vpe_ahb_clock(g)
 apply_vpe_core_clock(g)
 apply_vfe_power(g)
 apply_vfe_ahb_clock(g)
 apply_vfe_core_clock(g)
 apply_ijpeg_power(g)
 apply_ijpeg_reset_lines(g)
 apply_ijpeg_ns_padding(g)
 apply_ijpeg_core_clock(g)
 apply_ijpeg_ahb(g)
 apply_qup_complement_padding(g)
 apply_qup_apps(g)
 apply_slimbus_component_enable(g)
 apply_slimbus_component_ownership(g)
 apply_slimbus_rx_threshold(g)
 apply_slimbus_queue_latches(g)
 apply_slimbus_pending_rx(g)
 apply_slimbus_bam_unsubmitted_cursor(g)
 apply_slimbus_replayed_config(g)
 apply_slimbus_four_ee_profile(g)
 apply_slimbus_disabled_status(g)
 apply_slimbus_pgd_ownership(g)
 apply_slimbus_disabled_counters(g)
 apply_slimbus_disabled_pgd(g)
 apply_slimbus_enable_latches(g)
 apply_slimbus_bam(g)
 apply_ulpi_config(g)
 apply_slimbus_config(g)
 apply_smem_high_table(g)
 apply_smem_allocation_flags(g)
 apply_smem_empty_heap(g)
 apply_cold_smem(g)
 apply_gsbi_extra(g)
 apply_gsbi_config(g)
 apply_iommu_fingerprint(g)
 apply_iommu_bank(g)
 apply_iommu_registers(g)
 apply_iommu_context(g)
 apply_usb_core_reset(g)
 apply_usb_phy_ctrl(g)
 apply_usb_clock(g)
 apply_usb_config(g)
 apply_shared_imem_second_word(g)
 apply_shared_imem(g)
 apply_sc0_pause(g)
 apply_ce1_gates(g)
 apply_svc_plan(g)
 apply_slimbus_clock(g)
 apply_audio_pll(g)
 apply_slimbus_disabled(g)
 apply_lcc_status_plan(g)
 apply_lcc_zero_plan(g)
 apply_gsbi_bank(g)
 apply_gsbi_plan(g)
 apply_aux_extension(g)
 apply_aux_plan(g)
 apply_extra_plan(g)
 apply_vcodec_plan(g)
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3128417745 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x1000 or m.registers[0x244] or getattr(m,'gfx_axi_clock',None) is not None or g.get('kernel_debug_events'):raise ValueError('GFX AXI enable checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000244':raise ValueError('GFX AXI mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 import qcom_mmcc_config
 source=importlib.reload(qcom_mmcc_config);type(m).access.__code__=source.MmccConfig.access.__code__
 from mmcc_gfx_axi_clock import GfxAxiClock
 m.gfx_axi_clock=GfxAxiClock(m.registers,g['instruction_clock'].now);m.record['gfx_axi_clock']=m.gfx_axi_clock.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 g['out']['gfx_axi_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope=m.gfx_axi_clock.record['scope'],cpu_registers_ram_clock_and_existing_mmcc_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))

def apply_vcodec_plan(g):
 path=PLAN.with_name('live-mmcc-vcodec-axi.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3128421710 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0xbaff8 or m.registers[0x18]!=0x3aff8 or getattr(m,'vcodec_axi_clock',None) is not None or g.get('kernel_debug_events'):raise ValueError('Vcodec AXI checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000018':raise ValueError('Vcodec AXI mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 import qcom_mmcc_config,mmcc_gfx_axi_clock
 source=importlib.reload(qcom_mmcc_config);type(m).access.__code__=source.MmccConfig.access.__code__
 cls=importlib.reload(mmcc_gfx_axi_clock).VcodecAxiClock
 # Existing GFX instances keep their state and receive the shared reset-mask attribute.
 type(m.gfx_axi_clock).reset_mask=1<<16
 m.vcodec_axi_clock=cls(m.registers,g['instruction_clock'].now);m.record['vcodec_axi_clock']=m.vcodec_axi_clock.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 g['out']['vcodec_axi_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope=m.vcodec_axi_clock.record['scope'],cpu_registers_ram_clock_and_existing_mmcc_state_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_extra_plan(g):
 path=PLAN.with_name('live-mmcc-video-extra.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3128425529 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x207f8ff or m.registers[0x114]!=0x7f8ff or getattr(m,'vcodec_axi_extra',None) or g.get('kernel_debug_events'):raise ValueError('Video AXI-A/B checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000114':raise ValueError('Video AXI-A/B mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 import qcom_mmcc_config,mmcc_gfx_axi_clock
 source=importlib.reload(qcom_mmcc_config);type(m).access.__code__=source.MmccConfig.access.__code__
 clocks=importlib.reload(mmcc_gfx_axi_clock)
 m.vcodec_axi_extra={'A':clocks.VcodecAxiAClock(m.registers,g['instruction_clock'].now),'B':clocks.VcodecAxiBClock(m.registers,g['instruction_clock'].now)}
 m.record['vcodec_axi_extra']={k:v.record for k,v in m.vcodec_axi_extra.items()}
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 g['out']['video_axi_extra_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope={k:v.record['scope'] for k,v in m.vcodec_axi_extra.items()},cpu_registers_ram_clock_and_existing_mmcc_state_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_aux_plan(g):
 path=PLAN.with_name('live-mmcc-aux-axi.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3128433414 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x23aff8 or m.registers[0x18]!=0x3aff8 or getattr(m,'aux_axi_clocks',None) or g.get('kernel_debug_events'):raise ValueError('JPEG AXI checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000018':raise ValueError('JPEG AXI mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 import qcom_mmcc_config,mmcc_gfx_axi_clock
 source=importlib.reload(qcom_mmcc_config);type(m).access.__code__=source.MmccConfig.access.__code__
 clocks=importlib.reload(mmcc_gfx_axi_clock)
 m.aux_axi_clocks={name:clocks.AuxAxiClock(name,m.registers,g['instruction_clock'].now) for name in clocks.AuxAxiClock.PROFILES}
 m.record['aux_axi_clocks']={k:v.record for k,v in m.aux_axi_clocks.items()}
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 g['out']['aux_axi_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],profiles=list(m.aux_axi_clocks),scope=clocks.AuxAxiClock.__doc__,cpu_registers_ram_clock_and_existing_mmcc_state_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_aux_extension(g):
 path=PLAN.with_name('live-mmcc-aux-extend.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 count=g['kernel_instruction_estimate'];specs={3128437303:(0x20,0x2607f8ff,0x2207f8ff,('vpe','rot')),3128441384:(0x18,0x7aff8,0x3aff8,('vfe',))}
 if count not in specs:raise ValueError('AXI extension checkpoint mismatch')
 offset,pending,oldvalue,names=specs[count]
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=pending or m.registers[offset]!=oldvalue or any(name in m.aux_axi_clocks for name in names) or g.get('kernel_debug_events'):raise ValueError('AXI extension state mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!=hex(0x4000000+offset):raise ValueError('AXI mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 import mmcc_gfx_axi_clock
 clocks=importlib.reload(mmcc_gfx_axi_clock)
 for name in names:
  m.aux_axi_clocks[name]=clocks.AuxAxiClock(name,m.registers,g['instruction_clock'].now)
  m.record['aux_axi_clocks'][name]=m.aux_axi_clocks[name].record
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 g['out']['rot_vpe_axi_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope=clocks.AuxAxiClock.__doc__,cpu_registers_ram_clock_and_existing_mmcc_state_unchanged=True)
 path.rename(path.with_name(f'live-mmcc-aux-extend-{count}.applied.json'))

def apply_gsbi_plan(g):
 path=PLAN.with_name('live-gcc-gsbi3-hclk.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model']
 if g['kernel_instruction_estimate']!=3159933292 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x10 or m.values[0x2a00] or getattr(m,'gsbi3_hclk',None) is not None or g.get('kernel_debug_events'):raise ValueError('GSBI3 HCLK checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x902a00':raise ValueError('GSBI3 HCLK mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 import donor_gcc_config
 source=importlib.reload(donor_gcc_config)
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(source.GccConfig,name).__code__
 from gcc_gsbi3_hclk import Gsbi3Hclk
 m.gsbi3_hclk=Gsbi3Hclk(m.values,g['instruction_clock'].now);m.record['gsbi3_hclk']=m.gsbi3_hclk.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 g['out']['gsbi3_hclk_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope=m.gsbi3_hclk.record['scope'],cpu_registers_ram_clock_and_existing_gcc_state_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_gsbi_bank(g):
 path=PLAN.with_name('live-gcc-gsbi-hclks.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model']
 if g['kernel_instruction_estimate']!=3159941401 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x10 or m.values[0x2ac0] or getattr(m,'gsbi_hclks',None) is not None or g.get('kernel_debug_events'):raise ValueError('GSBI9 HCLK checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x902ac0':raise ValueError('GSBI9 HCLK mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.values),m.gsbi3_hclk.running,m.gsbi3_hclk.requested,m.gsbi3_hclk.deadline)
 import donor_gcc_config,gcc_gsbi3_hclk
 source=importlib.reload(donor_gcc_config)
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(source.GccConfig,name).__code__
 bank=importlib.reload(gcc_gsbi3_hclk).GsbiHclkBank
 m.gsbi_hclks=bank(m.values,g['instruction_clock'].now,m.gsbi3_hclk);m.record['gsbi_hclks']=m.gsbi_hclks.record
 assert m.gsbi_hclks.branches[3] is m.gsbi3_hclk
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.values),m.gsbi3_hclk.running,m.gsbi3_hclk.requested,m.gsbi3_hclk.deadline)
 g['out']['gsbi_hclk_bank_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope=bank.__doc__,existing_gsbi3_state_and_alias_preserved=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_lcc_zero_plan(g):
 path=PLAN.with_name('live-lcc-zero-writes.json')
 if not path.exists():return
 u=g['u'];m=g['lcc_model']
 if g['kernel_instruction_estimate']!=3178176272 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0 or g.get('kernel_debug_events'):raise ValueError('Disabled LCC zero-write checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x280000cc':raise ValueError('LCC SLIMBUS mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.pll_model.values))
 import qcom_lcc_config
 source=importlib.reload(qcom_lcc_config);type(m).write.__code__=source.LccConfig.write.__code__
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.pll_model.values))
 g['out']['lcc_disabled_zero_write_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope='Only zero writes to declared disabled NS/MD configuration; no source, gate, PLL lock or output enabled')
 path.rename(path.with_suffix('.applied.json'))

def apply_lcc_status_plan(g):
 path=PLAN.with_name('live-lcc-disabled-status.json')
 if not path.exists():return
 u=g['u'];m=g['lcc_model']
 if g['kernel_instruction_estimate']!=3178176300 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or g.get('kernel_debug_events'):raise ValueError('Disabled LCC status checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x280000d4':raise ValueError('LCC SLIMBUS status mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.pll_model.values))
 import qcom_lcc_config
 source=importlib.reload(qcom_lcc_config);type(m).read.__globals__['DISABLED_STATUS']=source.DISABLED_STATUS;type(m).read.__code__=source.LccConfig.read.__code__
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.pll_model.values))
 g['out']['lcc_disabled_status_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope='ENABLE-polarity inactive audio status for frozen zero NS/MD; nonzero programming still rejected')
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_disabled(g):
 path=PLAN.with_name('live-slimbus-disabled.json')
 if not path.exists():return
 u=g['u'];m=g['lcc_model']
 if g['kernel_instruction_estimate']!=3178176351 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x80 or hasattr(m,'slimbus_config') or g.get('kernel_debug_events'):raise ValueError('SLIMBUS M/N reset checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x280000cc':raise ValueError('SLIMBUS configuration mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.pll_model.values))
 import qcom_lcc_config
 source=importlib.reload(qcom_lcc_config)
 for name in ('read','write'):
  held=getattr(type(m),name);held.__globals__['SLIMBUS_DISABLED_MASKS']=source.SLIMBUS_DISABLED_MASKS;held.__code__=getattr(source.LccConfig,name).__code__
 m.slimbus_config={0xcc:0,0xd0:0};m.record['slimbus_disabled_configuration']=m.slimbus_config
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.pll_model.values))
 g['out']['slimbus_disabled_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope='SLIMBUS M/N reset/parameter latches while root/audio/SPS branch enables remain rejected; no frequency/output or lock supplied')
 path.rename(path.with_suffix('.applied.json'))

def apply_audio_pll(g):
 path=PLAN.with_name('live-audio-pll-vote.json')
 if not path.exists():return
 u=g['u'];b=g['gcc_config_model'].pll_model;v=b.vote_backend;a=g['lcc_model'].pll_model
 from lcc_audio_pll_vote import AudioPllVote,PARAMETERS
 if g['kernel_instruction_estimate']!=3178178323 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x110 or v.votes!=0x100 or getattr(v,'audio_backend',None) is not None or any(a.values.get(k)!=value for k,value in PARAMETERS.items()) or g.get('kernel_debug_events'):raise ValueError('Audio PLL vote checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x9034c0':raise ValueError('Audio PLL vote mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(a.values),dict(b.values),v.votes,v.pending,v.running,v.deadline)
 import qcom_pll8_vote,gcc_disabled_pll
 type(v).write.__code__=importlib.reload(qcom_pll8_vote).Pll8Vote.write.__code__
 updated=importlib.reload(gcc_disabled_pll).DisabledPllBank
 for obj in (a,b):
  for name in ('read','write'):getattr(type(obj),name).__code__=getattr(updated,name).__code__
 audio=AudioPllVote(a,g['instruction_clock'].now);a.audio_vote_backend=audio;v.audio_backend=audio;a.record['audio_pll_votes']=audio.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(a.values),dict(b.values),v.votes,v.pending,v.running,v.deadline)
 g['out']['audio_pll_vote_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope=audio.record['scope'],existing_pll8_state_and_parameters_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_clock(g):
 path=PLAN.with_name('live-slimbus-clock.json')
 if not path.exists():return
 u=g['u'];m=g['lcc_model'];audio=m.pll_model.audio_vote_backend
 if g['kernel_instruction_estimate']!=3178238411 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0xfc00035a or m.slimbus_config!={0xcc:0xfc00015a,0xd0:0x1fb} or getattr(m,'slimbus_clock',None) is not None or not audio.running or g.get('kernel_debug_events'):raise ValueError('SLIMbus root checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x280000cc':raise ValueError('SLIMbus root mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.slimbus_config),audio.voted,audio.running,audio.deadline)
 import qcom_lcc_config
 source=importlib.reload(qcom_lcc_config)
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(source.LccConfig,name).__code__
 from lcc_slimbus_clock import SlimbusClock
 m.slimbus_clock=SlimbusClock(m.slimbus_config,g['instruction_clock'].now,audio);m.record['slimbus_clock']=m.slimbus_clock.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.slimbus_config),audio.voted,audio.running,audio.deadline)
 g['out']['slimbus_clock_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope=m.slimbus_clock.record['scope'],cpu_ram_clock_parameters_and_pll_state_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_svc_plan(g):
 path=PLAN.with_name('live-user-svc-entry.json')
 if not path.exists():return
 u=g['u']
 from unicorn.arm_const import UC_ARM_REG_CPSR
 if g['kernel_instruction_estimate']!=3178894041 or u.reg_read(UC_ARM_REG_PC)!=0x77d020de or u.reg_read(UC_ARM_REG_CPSR)&31!=0x10 or g.get('svc_total',0) or g.get('kernel_debug_events') or g['out']['stop_reason']!='Unsupported native CPU exception 2 at 0x77d020de':raise ValueError('Pending user SVC checkpoint mismatch')
 import ast
 source=Path(__file__).with_name('probe_efi_entry.py');tree=ast.parse(source.read_text())
 node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='kernel_exception')
 namespace={};exec(compile(ast.Module(body=[node],type_ignores=[]),str(source),'exec'),namespace)
 old=g['kernel_exception'];new=namespace['kernel_exception']
 if old.__closure__ or new.__closure__:raise ValueError('SVC callback has unexpected closure')
 before=(g['kernel_instruction_estimate'],g['instruction_clock'].now(),device_fingerprints(g))
 old.__code__=new.__code__
 from arm_svc_entry import enter_svc
 event=enter_svc(u,2)
 if event is None:raise ValueError('Pending exception does not follow a real user SVC instruction')
 g['svc_events']=[event];g['svc_total']=1;g['out']['svc_delivery']=dict(total=1,events=g['svc_events'],limit=16384)
 assert before==(g['kernel_instruction_estimate'],g['instruction_clock'].now(),device_fingerprints(g))
 g['out']['svc_entry_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope='Deliver the already-pending native SVC once before resumption; CPU exception state changes architecturally, RAM/devices/time/count unchanged',pending_event=event)
 path.rename(path.with_suffix('.applied.json'))

def apply_ce1_gates(g):
 path=PLAN.with_name('live-gcc-ce1-gates.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model'];bank=m.gsbi_hclks
 if g['kernel_instruction_estimate']!=3182151630 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or 0x2720 in m.values or any(i in bank.branches for i in (13,14)) or g.get('kernel_debug_events'):raise ValueError('CE1 clock read checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x902720':raise ValueError('CE1 clock mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 import gcc_gsbi3_hclk
 cls=importlib.reload(gcc_gsbi3_hclk).GsbiHclkBank;cls.add_ce1(bank)
 assert before==(architectural_state(u),g['instruction_clock'].now(),{k:m.values[k] for k in before[2]}) and m.values[0x2720]==0
 g['out']['ce1_clock_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope='Referenced CE1 bus/core gates with individual timed CFPB-C halt bits; no crypto processing or completion')
 path.rename(path.with_suffix('.applied.json'))

def apply_sc0_pause(g):
 path=PLAN.with_name('live-sc0-votes-pause.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model']
 if g['kernel_instruction_estimate']!=3182161540 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or getattr(m,'sc0_votes',None) is not None or g.get('kernel_debug_events'):raise ValueError('SC0 clock vote read checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x903080':raise ValueError('SC0 vote register mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 import donor_gcc_config
 source=importlib.reload(donor_gcc_config)
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(source.GccConfig,name).__code__
 from gcc_sc0_votes import Sc0Votes
 m.sc0_votes=Sc0Votes(g['instruction_clock'].now,m.pll_model.vote_backend);m.record['sc0_clock_votes']=m.sc0_votes.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 from unicorn import UC_HOOK_CODE
 from unicorn.arm_const import UC_ARM_REG_R3
 record=dict(start_estimate=g['kernel_instruction_estimate'],completed=False,scope='User requested pause immediately after fixing the pending SC0 read')
 g['out']['sc0_fix_pause_boundary']=record
 handle=[]
 def stop_after_read(uc,address,size,data):
  if address!=0x85c3a1d2 or uc.reg_read(UC_ARM_REG_R3)!=0:raise RuntimeError('SC0 pending read did not return the disabled vote state')
  record.update(completed=True,pc=hex(address),estimate=g['kernel_instruction_estimate'],read_value=0)
  g['stop_reason_override']='SC0 clock-vote read fixed; user-requested checkpoint pause';uc.emu_stop();uc.hook_del(handle[0])
 handle.append(u.hook_add(UC_HOOK_CODE,stop_after_read,begin=0x85c3a1d2,end=0x85c3a1d2));u.ctl_remove_cache(0x85c3a1d0,0x85c3a1d7)
 g['out']['sc0_vote_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope=m.sc0_votes.record['scope'],cpu_ram_clock_and_existing_gcc_state_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_shared_imem(g):
 path=PLAN.with_name('live-shared-imem.json')
 if not path.exists():return
 u=g['u']
 from unicorn.arm_const import UC_ARM_REG_R4
 if g['kernel_instruction_estimate']!=3236133193 or u.reg_read(UC_ARM_REG_PC)!=0x85f23d28 or g.get('shared_imem') is not None or g.get('kernel_debug_events'):raise ValueError('qccdi shared IMEM checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R4),False,4).get('physical_address')!='0x2a03f00c':raise ValueError('qccdi shared IMEM mapping mismatch')
 from qcom_shared_imem import SharedImem,BASE
 if any(a<BASE+4096 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('Shared IMEM overlaps existing backing')
 before=(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 model=SharedImem();u.mmio_map(BASE,4096,model.read,None,model.write,None);g['shared_imem']=model;g['out']['shared_imem']=model.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 g['out']['shared_imem_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope=model.record['scope'],origin='Original qccdi8930.sys load at RVA2d28; LK platform/msm8960/include/platform/iomap.h',cpu_ram_pte_clock_and_count_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_shared_imem_second_word(g):
 path=PLAN.with_name('live-shared-imem-second-word.json')
 if not path.exists():return
 u=g['u'];m=g['shared_imem']
 from unicorn.arm_const import UC_ARM_REG_R4
 if g['kernel_instruction_estimate']!=3236141688 or u.reg_read(UC_ARM_REG_PC)!=0x85f23d8a or set(m.words)!={0xc} or g.get('kernel_debug_events'):raise ValueError('qccdi second IMEM word checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R4),False,4).get('physical_address')!='0x2a03f000':raise ValueError('qccdi second IMEM mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),m.words[0xc])
 m.words[0]=0
 import qcom_shared_imem
 m.record['scope']=importlib.reload(qcom_shared_imem).__doc__
 assert before==(architectural_state(u),g['instruction_clock'].now(),m.words[0xc])
 g['out']['shared_imem_second_word_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope='Second original qccdi8930 load at RVA2d8a; explicit zero initial retained word, no other IMEM input refined')
 path.rename(path.with_suffix('.applied.json'))

def apply_usb_config(g):
 path=PLAN.with_name('live-usb-hs1-config.json')
 if not path.exists():return
 u=g['u']
 from unicorn.arm_const import UC_ARM_REG_R3,UC_ARM_REG_R2
 if g['kernel_instruction_estimate']!=3372105365 or u.reg_read(UC_ARM_REG_PC)!=0x8176ed06 or u.reg_read(UC_ARM_REG_R2)!=0x80000000 or g.get('usb_config') is not None or g.get('kernel_debug_events'):raise ValueError('USB HS1 PORTSC checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R3),True,4).get('physical_address')!='0x12500184':raise ValueError('USB HS1 PORTSC mapping mismatch')
 from qcom_usb_config import UsbConfig,BASE
 if any(a<BASE+4096 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('USB HS1 overlaps existing backing')
 before=(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 model=UsbConfig();u.mmio_map(BASE,4096,model.read,None,model.write,None);g['usb_config']=model;g['out']['usb_config']=model.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 g['out']['usb_hs1_config_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope=model.record['scope'],cpu_ram_pte_clock_and_count_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_usb_clock(g):
 path=PLAN.with_name('live-usb-hs1-clock.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model']
 from unicorn.arm_const import UC_ARM_REG_R3,UC_ARM_REG_R2
 if g['kernel_instruction_estimate']!=3372105507 or u.reg_read(UC_ARM_REG_PC)!=0x8176ed06 or u.reg_read(UC_ARM_REG_R2)!=0 or getattr(m,'usb_hs1_clock',None) is not None or g.get('kernel_debug_events'):raise ValueError('USB HS1 clock checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R3),True,4).get('physical_address')!='0x90290c':raise ValueError('USB HS1 clock mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 import donor_gcc_config
 source=importlib.reload(donor_gcc_config)
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(source.GccConfig,name).__code__
 from gcc_usb_hs1_clock import UsbHs1Clock
 m.usb_hs1_clock=UsbHs1Clock(m.values,g['instruction_clock'].now,m.pll_model.vote_backend);m.record['usb_hs1_clock']=m.usb_hs1_clock.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),{k:m.values[k] for k in before[2]})
 g['out']['usb_hs1_clock_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope=m.usb_hs1_clock.record['scope'],cpu_ram_clock_and_existing_gcc_state_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_usb_phy_ctrl(g):
 path=PLAN.with_name('live-usb-phy-ctrl.json')
 if not path.exists():return
 u=g['u'];m=g['usb_config']
 from unicorn.arm_const import UC_ARM_REG_R3
 if g['kernel_instruction_estimate']!=3372105755 or u.reg_read(UC_ARM_REG_PC)!=0x8176ece6 or hasattr(m,'phy_ctrl') or g.get('kernel_debug_events'):raise ValueError('USB PHY control checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R3),False,4).get('physical_address')!='0x12500240':raise ValueError('USB PHY control mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),m.portsc)
 import qcom_usb_config
 source=importlib.reload(qcom_usb_config);type(m).access.__code__=source.UsbConfig.access.__code__
 m.phy_ctrl=0;m.record['phy_ctrl']=0
 assert before==(architectural_state(u),g['instruction_clock'].now(),m.portsc)
 g['out']['usb_phy_ctrl_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope='USB PHY reset/retention level latches only, reset initially deasserted virtual input; no ready or USB operation completion supplied',source='https://android.googlesource.com/kernel/msm/+/0698c1003780434e5d368daf37bcebbb07f3581d/include/linux/usb/msm_hsusb_hw.h')
 path.rename(path.with_suffix('.applied.json'))

def apply_usb_core_reset(g):
 path=PLAN.with_name('live-usb-core-reset.json')
 if not path.exists():return
 u=g['u'];m=g['usb_config']
 from unicorn.arm_const import UC_ARM_REG_R3
 if g['kernel_instruction_estimate']!=3372105894 or u.reg_read(UC_ARM_REG_PC)!=0x8176ece6 or hasattr(m,'usbcmd') or g.get('kernel_debug_events'):raise ValueError('USB core command checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R3),False,4).get('physical_address')!='0x12500140':raise ValueError('USB core command mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),m.portsc,m.phy_ctrl)
 import qcom_usb_config
 source=importlib.reload(qcom_usb_config);type(m).access.__code__=source.UsbConfig.access.__code__
 m.usbcmd=0;m.clock=g['instruction_clock'].now;m.clock_backend=g['gcc_config_model'].usb_hs1_clock;m.reset_deadline=None;m.record['core_reset_completions']=0
 assert before==(architectural_state(u),g['instruction_clock'].now(),m.portsc,m.phy_ctrl)
 g['out']['usb_core_reset_upgrade']=dict(checkpoint=g['kernel_instruction_estimate'],scope='USBCMD halted/reset-only profile,10us virtual reset self-clear gated by actual virtual source-clock availability; run/transactions still rejected; inert PHY/PORTSC configuration retained')
 path.rename(path.with_suffix('.applied.json'))

def apply_iommu_context(g):
 path=PLAN.with_name('live-iommu-context.json')
 if not path.exists():return
 u=g['u']
 from unicorn.arm_const import UC_ARM_REG_R3,UC_ARM_REG_R2
 if g['kernel_instruction_estimate']!=3376733382 or u.reg_read(UC_ARM_REG_PC)!=0x8a228436 or u.reg_read(UC_ARM_REG_R2)!=0 or g.get('iommu_context') is not None or g.get('kernel_debug_events'):raise ValueError('IOMMU context checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R3)+0x800,True,4).get('physical_address')!='0x7400800':raise ValueError('IOMMU context mapping mismatch')
 from qcom_iommu_context import IommuContext,BASE
 if any(a<BASE+4096 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('IOMMU context overlaps existing backing')
 before=(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 model=IommuContext();u.mmio_map(BASE,4096,model.read,None,model.write,None);g['iommu_context']=model;g['out']['iommu_context']=model.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 path.rename(path.with_suffix('.applied.json'))

def apply_iommu_registers(g):
 path=PLAN.with_name('live-iommu-registers.json')
 if not path.exists():return
 u=g['u'];m=g['iommu_context']
 if g['kernel_instruction_estimate']!=3376733440 or u.reg_read(UC_ARM_REG_PC)!=0x8a2284f8 or m.record['invalidations']!=1 or m.tlb:raise ValueError('IOMMU initialization mismatch')
 source=importlib.reload(__import__('qcom_iommu_context'));type(m).access.__code__=source.IommuContext.access.__code__
 m.registers=source.IommuContext().registers;m.record['scope']=source.__doc__
 path.rename(path.with_suffix('.applied.json'))

def apply_iommu_bank(g):
 path=PLAN.with_name('live-iommu-bank.json')
 if not path.exists():return
 plan=json.loads(path.read_text());u=g['u']
 from unicorn.arm_const import UC_ARM_REG_R4
 if g['kernel_instruction_estimate']!=plan['count'] or u.reg_read(UC_ARM_REG_PC) not in (0x8a2284f8,0x8a228436) or g.get('kernel_debug_events'):raise ValueError('IOMMU bank checkpoint mismatch')
 from unicorn.arm_const import UC_ARM_REG_R3,UC_ARM_REG_R2
 write=u.reg_read(UC_ARM_REG_PC)==0x8a228436
 if write and u.reg_read(UC_ARM_REG_R2)!=0:raise ValueError('Nonzero IOMMU invalidation')
 address=describe_mapping(u,u.reg_read(UC_ARM_REG_R3)+0x800 if write else u.reg_read(UC_ARM_REG_R4),write,4).get('physical_address');base=int(address,16)-(0x800 if write else 0)
 if base!=plan['base'] or not (0x07200000<=base<0x07f00000 and (base&0xfffff)<0x10000) or base&4095:raise ValueError('IOMMU bank mapping mismatch')
 from qcom_iommu_context import IommuContext
 if any(a<base+4096 and base<=b for a,b,_ in u.mem_regions()):raise ValueError('IOMMU bank overlaps')
 m=IommuContext();u.mmio_map(base,4096,m.read,None,m.write,None);g.setdefault('iommu_contexts',{})[base]=m;g['out'].setdefault('iommu_contexts',{})[hex(base)]=m.record
 path.rename(path.with_name('live-iommu-bank-'+str(base)+'.applied.json'))

def apply_iommu_fingerprint(g):
 path=PLAN.with_name('live-iommu-fingerprint.json')
 if not path.exists():return
 import ast,checkpoint_codec
 tree=ast.parse(Path(checkpoint_codec.__file__).read_text())
 fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='device_fingerprints')
 namespace={};exec(compile(ast.Module(body=[fn],type_ignores=[]),checkpoint_codec.__file__,'exec'),checkpoint_codec.__dict__,namespace)
 checkpoint_codec.device_fingerprints.__code__=namespace['device_fingerprints'].__code__
 assert 'iommu_context' in checkpoint_codec.device_fingerprints(g)
 path.rename(path.with_suffix('.applied.json'))

def apply_gsbi_config(g):
 path=PLAN.with_name('live-gsbi-config.json')
 if not path.exists():return
 u=g['u']
 from unicorn.arm_const import UC_ARM_REG_R3
 if g['kernel_instruction_estimate']!=json.loads(path.read_text()).get('count',3381203447) or u.reg_read(UC_ARM_REG_PC)!=0x8170ca82 or g.get('gsbi_config') is not None or g.get('kernel_debug_events'):raise ValueError('GSBI checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R3),False,4).get('physical_address')!='0x16200000':raise ValueError('GSBI mapping mismatch')
 from qcom_gsbi_config import GsbiConfig,BASE
 if any(a<BASE+4096 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('GSBI overlaps')
 before=architectural_state(u);m=GsbiConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None);g['gsbi_config']=m;g['out']['gsbi_config']=m.record
 assert before==architectural_state(u)
 path.rename(path.with_suffix('.applied.json'))

def apply_gsbi_extra(g):
 path=PLAN.with_name('live-gsbi-extra.json')
 if not path.exists():return
 plan=json.loads(path.read_text());u=g['u']
 from unicorn.arm_const import UC_ARM_REG_R3
 if g['kernel_instruction_estimate']!=plan['count'] or u.reg_read(UC_ARM_REG_PC)!=0x8170ca82 or g.get('kernel_debug_events'):raise ValueError('GSBI additional checkpoint mismatch')
 base=int(describe_mapping(u,u.reg_read(UC_ARM_REG_R3),False,4)['physical_address'],16)
 if base!=plan['base'] or base not in (0x1a100000,0x12480000):raise ValueError('GSBI additional mapping mismatch')
 from qcom_gsbi_config import GsbiConfig
 if any(a<base+4096 and base<=b for a,b,_ in u.mem_regions()):raise ValueError('GSBI additional overlap')
 m=GsbiConfig();u.mmio_map(base,4096,m.read,None,m.write,None);g['gsbi_config'].extra=getattr(g['gsbi_config'],'extra',{});g['gsbi_config'].extra[base]=m;g['out']['gsbi_config'].setdefault('extra',{})[hex(base)]=m.record
 path.rename(path.with_name('live-gsbi-extra-'+str(base)+'.applied.json'))

def apply_cold_smem(g):
 path=PLAN.with_name('live-cold-smem.json')
 if not path.exists():return
 u=g['u']
 from unicorn.arm_const import UC_ARM_REG_R3
 if g['kernel_instruction_estimate']!=3381848013 or u.reg_read(UC_ARM_REG_PC)!=0x81717040 or g.get('cold_smem') is not None or g.get('kernel_debug_events'):raise ValueError('SMEM checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R3),False,4).get('physical_address')!='0x800000c0':raise ValueError('SMEM heap mapping mismatch')
 from qcom_cold_smem import ColdSmem,BASE
 if any(a<BASE+4096 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('SMEM overlaps')
 m=ColdSmem();u.mmio_map(BASE,4096,m.read,None,m.write,None);g['cold_smem']=m;g['out']['cold_smem']=m.record
 path.rename(path.with_suffix('.applied.json'))

def apply_smem_empty_heap(g):
 path=PLAN.with_name('live-smem-empty-heap.json')
 if not path.exists():return
 u=g['u'];m=g['cold_smem']
 if g['kernel_instruction_estimate']!=3381848280 or u.reg_read(UC_ARM_REG_PC)!=0x8171720c or m.record['initialized']!=0 or m.record['reads']!=2:raise ValueError('SMEM allocation checkpoint mismatch')
 source=importlib.reload(__import__('qcom_cold_smem'));type(m).read.__code__=source.ColdSmem.read.__code__;m.record['scope']=source.__doc__
 path.rename(path.with_suffix('.applied.json'))

def apply_smem_allocation_flags(g):
 path=PLAN.with_name('live-smem-flags.json')
 if not path.exists():return
 u=g['u'];m=g['cold_smem']
 if g['kernel_instruction_estimate']!=3381848554 or u.reg_read(UC_ARM_REG_PC)!=0x8171720c or m.record['initialized']!=0:raise ValueError('SMEM empty allocation table mismatch')
 source=importlib.reload(__import__('qcom_cold_smem'));type(m).read.__code__=source.ColdSmem.read.__code__;m.record['scope']=source.__doc__
 path.rename(path.with_suffix('.applied.json'))

def apply_smem_high_table(g):
 path=PLAN.with_name('live-smem-high-table.json')
 if not path.exists():return
 u=g['u'];m=g['cold_smem']
 if g['kernel_instruction_estimate']!=3381848831 or u.reg_read(UC_ARM_REG_PC)!=0x8171720c or m.record['initialized']!=0:raise ValueError('SMEM high table checkpoint mismatch')
 source=importlib.reload(__import__('qcom_cold_smem'));type(m).read_high=source.ColdSmem.read_high
 base=source.BASE+4096
 if any(a<base+4096 and base<=b for a,b,_ in u.mem_regions()):raise ValueError('SMEM high table overlap')
 u.mmio_map(base,4096,m.read_high,None,m.write,None)
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_config(g):
 path=PLAN.with_name('live-slimbus-config.json')
 if not path.exists():return
 u=g['u']
 from unicorn.arm_const import UC_ARM_REG_R2,UC_ARM_REG_R3
 if g['kernel_instruction_estimate']!=3383731907 or u.reg_read(UC_ARM_REG_PC)!=0x8174c282 or u.reg_read(UC_ARM_REG_R3)!=0xff000000 or g.get('slimbus_config') is not None or g.get('kernel_debug_events'):raise ValueError('SLIMbus checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R2)+0x210,True,4).get('physical_address')!='0x28080210':raise ValueError('SLIMbus mapping mismatch')
 from qcom_slimbus_config import SlimbusConfig,BASE
 if any(a<BASE+8192 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('SLIMbus overlaps')
 m=SlimbusConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None);u.mmio_map(BASE+4096,4096,m.read_high,None,m.write_high,None);g['slimbus_config']=m;g['out']['slimbus_config']=m.record
 path.rename(path.with_suffix('.applied.json'))

def apply_ulpi_config(g):
 path=PLAN.with_name('live-ulpi-config.json')
 if not path.exists():return
 u=g['u'];m=g['usb_config']
 from unicorn.arm_const import UC_ARM_REG_R3,UC_ARM_REG_R2
 if g['kernel_instruction_estimate'] not in (3392144582,3392144615) or u.reg_read(UC_ARM_REG_PC)!=0x8176ed06 or u.reg_read(UC_ARM_REG_R2)!=0x600d0004 or getattr(m,'ulpi',None) is not None or m.phy_ctrl!=2 or g.get('kernel_debug_events'):raise ValueError('ULPI checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R3),True,4).get('physical_address')!='0x12500170':raise ValueError('ULPI mapping mismatch')
 source=importlib.reload(__import__('qcom_usb_config'));type(m).access.__code__=source.UsbConfig.access.__code__
 from qcom_ulpi_config import UlpiConfig
 m.ulpi=UlpiConfig(m);m.record['ulpi']=m.ulpi.record
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_bam(g):
 path=PLAN.with_name('live-slimbus-bam.json')
 if not path.exists():return
 u=g['u']
 if g['kernel_instruction_estimate']!=3628008506 or u.reg_read(UC_ARM_REG_PC)!=0x817d84b8 or g.get('kernel_debug_events'):raise ValueError('SLIMbus BAM checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0)+0xf80,False,4).get('physical_address')!='0x28084f80':raise ValueError('SLIMbus BAM mapping mismatch')
 from slimbus_bam_config import SlimbusBam,BASE
 if any(a<BASE+8192 and BASE<b for a,b in g['demand_ram'].ranges) or any(a<BASE+8192 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('SLIMbus BAM overlaps existing RAM/MMIO')
 before=(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 m=SlimbusBam();u.mmio_map(BASE,8192,m.read,None,m.write,None)
 assert before==(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 g['cold_bam_models'][hex(BASE)]=m;g['out']['slimbus_bam_config']=m.record
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_enable_latches(g):
 path=PLAN.with_name('live-slimbus-enable-latches.json')
 if not path.exists():return
 u=g['u'];m=g['slimbus_config']
 if g['kernel_instruction_estimate']!=3628494320 or u.reg_read(UC_ARM_REG_PC)!=0x81749e76 or g.get('kernel_debug_events') or 0x200 in m.registers:raise ValueError('SLIMbus manager enable checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0)+0x200,False,4).get('physical_address')!='0x28080200':raise ValueError('SLIMbus manager mapping mismatch')
 source=importlib.reload(__import__('qcom_slimbus_config'));type(m).access.__code__=source.SlimbusConfig.access.__code__
 m.registers.update({o:0 for o in (0x200,0x400,0x600,0x1000)});m.record['scope']=source.__doc__
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_disabled_pgd(g):
 path=PLAN.with_name('live-slimbus-disabled-pgd.json')
 if not path.exists():return
 u=g['u'];m=g['slimbus_config']
 if g['kernel_instruction_estimate']!=3628494350 or u.reg_read(UC_ARM_REG_PC)!=0x817428bc or getattr(m,'pgd',None) is not None or any(m.registers[o] for o in (0x200,0x400,0x600,0x1000)) or g.get('kernel_debug_events'):raise ValueError('SLIMbus disabled PGD checkpoint mismatch')
 source=importlib.reload(__import__('qcom_slimbus_config'));type(m).access.__code__=source.SlimbusConfig.access.__code__
 from slimbus_disabled_pgd import DisabledPgd
 m.pgd=DisabledPgd();m.record['pgd']=m.pgd.record
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_disabled_counters(g):
 path=PLAN.with_name('live-slimbus-disabled-counters.json')
 if not path.exists():return
 u=g['u'];m=g['slimbus_config'].pgd
 if g['kernel_instruction_estimate']!=3628495002 or u.reg_read(UC_ARM_REG_PC)!=0x81749e0e or g.get('kernel_debug_events'):raise ValueError('SLIMbus disabled counter checkpoint mismatch')
 from unicorn.arm_const import UC_ARM_REG_R5
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R5)+u.reg_read(UC_ARM_REG_R1),False,4).get('physical_address')!='0x28081600':raise ValueError('SLIMbus disabled counter mapping mismatch')
 source=importlib.reload(__import__('slimbus_disabled_pgd'));type(m).owns.__code__=source.DisabledPgd.owns.__code__;type(m).access.__code__=source.DisabledPgd.access.__code__
 m.record['disabled_counter_banks']=6
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_pgd_ownership(g):
 path=PLAN.with_name('live-slimbus-pgd-ownership.json')
 if not path.exists():return
 u=g['u'];m=g['slimbus_config'].pgd
 if g['kernel_instruction_estimate']!=3628495259 or u.reg_read(UC_ARM_REG_PC)!=0x8174298c or g.get('kernel_debug_events') or getattr(m,'control',None) is not None:raise ValueError('SLIMbus PGD ownership checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R1)+0x1024,True,4).get('physical_address')!='0x28081024' or u.reg_read(UC_ARM_REG_R0)!=0xfe0000:raise ValueError('SLIMbus PGD ownership store mismatch')
 source=importlib.reload(__import__('slimbus_disabled_pgd'));m.control=source.DisabledPgd().control;m.record['control']=m.control
 type(m).owns.__code__=source.DisabledPgd.owns.__code__;type(m).access.__code__=source.DisabledPgd.access.__code__
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_disabled_status(g):
 path=PLAN.with_name('live-slimbus-disabled-status.json')
 if not path.exists():return
 u=g['u'];m=g['slimbus_config']
 from unicorn.arm_const import UC_ARM_REG_R2
 if g['kernel_instruction_estimate']!=3628572584 or u.reg_read(UC_ARM_REG_PC)!=0x81746f2e or any(m.registers[o] for o in (0x200,0x400,0x600,0x1000)) or g.get('kernel_debug_events'):raise ValueError('SLIMbus disabled status checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R2)+0x204,False,4).get('physical_address')!='0x28080204':raise ValueError('SLIMbus disabled status mapping mismatch')
 source=importlib.reload(__import__('qcom_slimbus_config'));type(m).access.__code__=source.SlimbusConfig.access.__code__
 m.record['disabled_status_scope']='MGR_STATUS virtual zero input only while all component enable latches are zero; active status remains unsupported'
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_four_ee_profile(g):
 path=PLAN.with_name('live-slimbus-four-ee-profile.json')
 if not path.exists():return
 u=g['u'];m=g['cold_bam_models']['0x28084000']
 if g['kernel_instruction_estimate']!=3628008506 or u.reg_read(UC_ARM_REG_PC)!=0x817d84b8 or m.state['ctrl']!=0 or m.record['accesses'] or g.get('kernel_debug_events'):raise ValueError('SLIMbus cold replay checkpoint mismatch')
 source=importlib.reload(__import__('slimbus_bam_config'))
 for name in ('ee','read','write'):getattr(type(m),name).__code__=getattr(source.SlimbusBam,name).__code__
 type(m).trust_index=source.SlimbusBam.trust_index
 m.profile['ees']=4;m.ee_masks[:]=[0]*4;m.trust=[0]*16;m.trust_global=0;m.record['trust']=m.trust;m.record['scope']=source.__doc__
 g['out']['slimbus_four_ee_profile']=dict(required_policy_entries=4,policy_count_address='0x82d1c728',evidence='Previous guest policy count4 exceeded NUM_EES2 and returned before pipe-context allocation',guest_state_and_count_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_replayed_config(g):
 path=PLAN.with_name('live-slimbus-replayed-config.json')
 if not path.exists():return
 p=json.loads(path.read_text());u=g['u'];m=g['slimbus_config']
 if g['kernel_instruction_estimate']!=p['count'] or u.reg_read(UC_ARM_REG_PC)!=0x81749e76 or 0x200 in m.registers or g.get('kernel_debug_events'):raise ValueError('SLIMbus replayed configuration mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0)+0x200,False,4).get('physical_address')!='0x28080200':raise ValueError('SLIMbus replayed configuration mapping mismatch')
 source=importlib.reload(__import__('qcom_slimbus_config'));type(m).access.__code__=source.SlimbusConfig.access.__code__
 m.registers.update({o:0 for o in (0x200,0x400,0x600,0x1000)})
 from slimbus_disabled_pgd import DisabledPgd
 m.pgd=DisabledPgd();m.record['pgd']=m.pgd.record;m.record['scope']=source.__doc__
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_bam_unsubmitted_cursor(g):
 path=PLAN.with_name('live-slimbus-bam-unsubmitted-cursor.json')
 if not path.exists():return
 u=g['u'];m=g['cold_bam_models']['0x28084000']
 if g['kernel_instruction_estimate']!=3629087668 or u.reg_read(UC_ARM_REG_PC)!=0x817d9cee or hasattr(m,'dma_backend') or any(f.get('producer',0) or f['consumer'] for f in m.fifos) or g.get('kernel_debug_events'):raise ValueError('SLIMbus BAM cursor checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R1)+0x1018,False,4).get('physical_address')!='0x28085018':raise ValueError('SLIMbus BAM cursor mapping mismatch')
 source=importlib.reload(__import__('slimbus_bam_config'));type(m).read.__code__=source.SlimbusBam.read.__code__
 m.record['event_read_scope']='Unsubmitted FIFO event cursor reads reset value0; descriptor submissions and completions remain unsupported'
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_pending_rx(g):
 path=PLAN.with_name('live-slimbus-pending-rx.json')
 if not path.exists():return
 u=g['u'];m=g['cold_bam_models']['0x28084000']
 from unicorn.arm_const import UC_ARM_REG_R3
 if g['kernel_instruction_estimate']!=3629087677 or u.reg_read(UC_ARM_REG_PC)!=0x817d9cfc or u.reg_read(UC_ARM_REG_R3)!=8 or hasattr(m,'dma_backend') or g.get('kernel_debug_events'):raise ValueError('SLIMbus pending RX checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R1)+0x1018,True,4).get('physical_address')!='0x28085018':raise ValueError('SLIMbus pending RX mapping mismatch')
 from slimbus_pending_rx import PendingRx
 before=(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 backend=PendingRx(u,m);backend.ordinary(m.fifos[0]['desc_addr'],m.fifos[0]['desc_bytes'])
 assert before==(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 m.dma_backend=backend;m.record['pending_rx']=backend.record
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_queue_latches(g):
 path=PLAN.with_name('live-slimbus-queue-latches.json')
 if not path.exists():return
 u=g['u'];m=g['slimbus_config']
 from unicorn.arm_const import UC_ARM_REG_R3
 if g['kernel_instruction_estimate']!=3629198787 or u.reg_read(UC_ARM_REG_PC)!=0x8174a10e or u.reg_read(UC_ARM_REG_R3)!=8 or m.registers[0x200]!=0 or g.get('kernel_debug_events'):raise ValueError('SLIMbus message queue configuration mismatch')
 source=importlib.reload(__import__('qcom_slimbus_config'));type(m).access.__code__=source.SlimbusConfig.access.__code__
 m.record['queue_config_scope']='MGR_CFG queue-enable bits3:1 latch configuration; no TX execution, active manager ready or transfer completion provided'
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_rx_threshold(g):
 path=PLAN.with_name('live-slimbus-rx-threshold.json')
 if not path.exists():return
 u=g['u'];m=g['slimbus_config']
 if g['kernel_instruction_estimate']!=3629198829 or u.reg_read(UC_ARM_REG_PC)!=0x81747176 or 0x208 in m.registers or g.get('kernel_debug_events'):raise ValueError('SLIMbus RX threshold checkpoint mismatch')
 source=importlib.reload(__import__('qcom_slimbus_config'));type(m).access.__code__=source.SlimbusConfig.access.__code__;m.registers[0x208]=0
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_component_ownership(g):
 path=PLAN.with_name('live-slimbus-component-ownership.json')
 if not path.exists():return
 u=g['u'];m=g['slimbus_config']
 if g['kernel_instruction_estimate']!=3629198936 or u.reg_read(UC_ARM_REG_PC)!=0x81749cd8 or 0x14 in m.registers or m.registers[0x200]&1 or g.get('kernel_debug_events'):raise ValueError('SLIMbus component ownership checkpoint mismatch')
 source=importlib.reload(__import__('qcom_slimbus_config'));type(m).access.__code__=source.SlimbusConfig.access.__code__;m.registers[0x14]=0
 path.rename(path.with_suffix('.applied.json'))

def apply_slimbus_component_enable(g):
 path=PLAN.with_name('live-slimbus-component-enable.json')
 if not path.exists():return
 u=g['u'];m=g['slimbus_config']
 if g['kernel_instruction_estimate']!=3629199013 or u.reg_read(UC_ARM_REG_PC)!=0x81749d9e or 0 in m.registers or g.get('kernel_debug_events'):raise ValueError('SLIMbus component enable checkpoint mismatch')
 source=importlib.reload(__import__('qcom_slimbus_config'));type(m).access.__code__=source.SlimbusConfig.access.__code__;m.registers[0]=0
 path.rename(path.with_suffix('.applied.json'))

def apply_qup_apps(g):
 path=PLAN.with_name('live-qup-apps.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model']
 if g['kernel_instruction_estimate']!=3654956670 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x800 or getattr(m,'qup_apps',None) is not None or g.get('kernel_debug_events'):raise ValueError('QUP clock checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x902a2c':raise ValueError('QUP GSBI4 clock mapping mismatch')
 from gcc_qup_apps import QupApps
 for off in (*range(0x29c8,0x2b29,0x20),*range(0x29cc,0x2b2d,0x20)):
  if m.values.get(off,0):raise ValueError('Nonzero preexisting QUP clock configuration')
 source=importlib.reload(__import__('donor_gcc_config'))
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(source.GccConfig,name).__code__
 before=(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 m.qup_apps=QupApps(m.values,g['instruction_clock'].now,m.pll_model.vote_backend);m.record['qup_apps']=m.qup_apps.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 path.rename(path.with_suffix('.applied.json'))

def apply_qup_complement_padding(g):
 path=PLAN.with_name('live-qup-complement-padding.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model'].qup_apps
 if g['kernel_instruction_estimate']!=3654963780 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x1fffb or g.get('kernel_debug_events'):raise ValueError('QUP complement padding checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x902a28':raise ValueError('QUP MD padding mapping mismatch')
 source=importlib.reload(__import__('gcc_qup_apps'));type(m).write.__code__=source.QupApps.write.__code__
 m.record['padding_scope']='Explicit virtual write-ignore of redundant zero/ff padding in donor16-bit complement N fields; effective8-bit M/N and frequency unchanged; other extension patterns rejected'
 path.rename(path.with_suffix('.applied.json'))

def apply_ijpeg_ahb(g):
 path=PLAN.with_name('live-ijpeg-ahb.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3667291690 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x74041620 or m.registers[8]!=0x74041600 or getattr(m,'aux_ahb_clocks',None) is not None or g.get('kernel_debug_events'):raise ValueError('IJPEG AHB checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000008':raise ValueError('IJPEG AHB mapping mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 from mmcc_ijpeg_ahb_clock import IjpegAhbClock
 before=(architectural_state(u),dict(m.registers),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 m.aux_ahb_clocks={'ijpeg':IjpegAhbClock(g['instruction_clock'].now)};m.record['aux_ahb_clocks']={k:v.record for k,v in m.aux_ahb_clocks.items()}
 assert before==(architectural_state(u),dict(m.registers),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 path.rename(path.with_suffix('.applied.json'))

def apply_ijpeg_core_clock(g):
 path=PLAN.with_name('live-ijpeg-core-clock.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3667296875 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0xff0001 or m.registers[0x98]!=0xff0000 or getattr(m,'ijpeg_clock',None) is not None or g.get('kernel_debug_events'):raise ValueError('IJPEG core clock checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000098':raise ValueError('IJPEG core clock mapping mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 from mmcc_ijpeg_clock import IjpegClock
 m.ijpeg_clock=IjpegClock(m.registers,g['instruction_clock'].now,m.pll_model,g['gcc_config_model'].pll_model.vote_backend);m.record['ijpeg_clock']=m.ijpeg_clock.record
 path.rename(path.with_suffix('.applied.json'))

def apply_ijpeg_ns_padding(g):
 path=PLAN.with_name('live-ijpeg-ns-padding.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model'].ijpeg_clock
 if g['kernel_instruction_estimate']!=3667304414 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0xfaff00 or g.get('kernel_debug_events'):raise ValueError('IJPEG NS padding checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x40000a0':raise ValueError('IJPEG NS padding mapping mismatch')
 source=importlib.reload(__import__('mmcc_ijpeg_clock'));type(m).write.__code__=source.IjpegClock.write.__code__
 m.record['padding_scope']='Explicit virtual write-ignore of zero/all-one NS11:8 padding outside reference fields; known M/N, divider and source bits preserved; partial padding rejected'
 path.rename(path.with_suffix('.applied.json'))

def apply_ijpeg_reset_lines(g):
 path=PLAN.with_name('live-ijpeg-reset-lines.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3667304978 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x4000 or m.registers[0x208]!=0 or g.get('kernel_debug_events'):raise ValueError('IJPEG reset checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000208':raise ValueError('IJPEG reset mapping mismatch')
 masks=m.access.__func__.__globals__['MASKS']
 for off,bit in ((0x208,14),(0x20c,7),(0x210,9)):
  if masks[off]&(1<<bit):raise ValueError('IJPEG reset already accepted')
 for off,bit in ((0x208,14),(0x20c,7),(0x210,9)):masks[off]|=1<<bit
 importlib.reload(__import__('mmcc_reset_lines'))
 path.rename(path.with_suffix('.applied.json'))

def apply_ijpeg_power(g):
 path=PLAN.with_name('live-ijpeg-power.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3667305216 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or m.registers.get(0x1a0,0) or getattr(m,'ijpeg_power',None) is not None or g.get('kernel_debug_events'):raise ValueError('IJPEG power checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x40001a0':raise ValueError('IJPEG power mapping mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 power=importlib.reload(__import__('mmcc_footswitch_status'));type(m.power_model).status.__code__=power.FootswitchStatus.status.__code__
 importlib.reload(__import__('mmcc_mdp_power'))
 IjpegPower=importlib.reload(__import__('mmcc_ijpeg_power')).IjpegPower
 m.ijpeg_power=IjpegPower(m.registers,g['instruction_clock'].now);m.power_model.jpeg=m.ijpeg_power;m.record['ijpeg_power']=m.ijpeg_power.record
 path.rename(path.with_suffix('.applied.json'))


def apply_vfe_core_clock(g):
 path=PLAN.with_name('live-vfe-core-clock.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3680978870 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0xff0004 or m.registers[0x104]!=0xff0000 or getattr(m,'vfe_clock',None) is not None or g.get('kernel_debug_events'):raise ValueError('VFE core clock checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000104':raise ValueError('VFE core clock mapping mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 from mmcc_vfe_clock import VfeClock
 m.vfe_clock=VfeClock(m.registers,g['instruction_clock'].now,m.pll_model,g['gcc_config_model'].pll_model.vote_backend);m.record['vfe_clock']=m.vfe_clock.record
 path.rename(path.with_suffix('.applied.json'))

def apply_vfe_ahb_clock(g):
 path=PLAN.with_name('live-vfe-ahb-clock.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3680989414 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x74043620 or m.registers[8]!=0x74041620 or 'vfe' in m.aux_ahb_clocks or g.get('kernel_debug_events'):raise ValueError('VFE AHB checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000008':raise ValueError('VFE AHB mapping mismatch')
 from mmcc_vfe_ahb_clock import VfeAhbClock
 m.aux_ahb_clocks['vfe']=VfeAhbClock(g['instruction_clock'].now);m.record['aux_ahb_clocks']['vfe']=m.aux_ahb_clocks['vfe'].record
 path.rename(path.with_suffix('.applied.json'))


def apply_vfe_power(g):
 path=PLAN.with_name('live-vfe-power.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3681000219 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x11f or m.registers.get(0x198)!=0x1f or getattr(m,'vfe_power',None) is not None or g.get('kernel_debug_events'):raise ValueError('VFE power checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000198':raise ValueError('VFE power mapping mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 power=importlib.reload(__import__('mmcc_footswitch_status'));type(m.power_model).status.__code__=power.FootswitchStatus.status.__code__
 from mmcc_vfe_power import VfePower
 m.vfe_power=VfePower(m.registers,g['instruction_clock'].now);m.power_model.vfe=m.vfe_power;m.record['vfe_power']=m.vfe_power.record
 path.rename(path.with_suffix('.applied.json'))


def apply_vpe_core_clock(g):
 path=PLAN.with_name('live-vpe-core-clock.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3692313107 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0xf000 or m.registers.get(0x118)!=0 or getattr(m,'vpe_clock',None) is not None or g.get('kernel_debug_events'):raise ValueError('VPE core checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000118':raise ValueError('VPE core mapping mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 from mmcc_vpe_clock import VpeClock
 m.vpe_clock=VpeClock(m.registers,g['instruction_clock'].now,m.pll_model,g['gcc_config_model'].pll_model.vote_backend);m.record['vpe_clock']=m.vpe_clock.record
 path.rename(path.with_suffix('.applied.json'))

def apply_vpe_ahb_clock(g):
 path=PLAN.with_name('live-vpe-ahb-clock.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3692313231 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x74053620 or m.registers[8]!=0x74043620 or 'vpe' in m.aux_ahb_clocks or g.get('kernel_debug_events'):raise ValueError('VPE AHB checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000008':raise ValueError('VPE AHB mapping mismatch')
 from mmcc_vpe_ahb_clock import VpeAhbClock
 m.aux_ahb_clocks['vpe']=VpeAhbClock(g['instruction_clock'].now);m.record['aux_ahb_clocks']['vpe']=m.aux_ahb_clocks['vpe'].record
 path.rename(path.with_suffix('.applied.json'))


def apply_vpe_power(g):
 path=PLAN.with_name('live-vpe-power.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3692313545 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x11f or m.registers.get(0x19c)!=0x1f or getattr(m,'vpe_power',None) is not None or g.get('kernel_debug_events'):raise ValueError('VPE power checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x400019c':raise ValueError('VPE power mapping mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 power=importlib.reload(__import__('mmcc_footswitch_status'));type(m.power_model).status.__code__=power.FootswitchStatus.status.__code__
 from mmcc_vpe_power import VpePower
 m.vpe_power=VpePower(m.registers,g['instruction_clock'].now);m.power_model.vpe=m.vpe_power;m.record['vpe_power']=m.vpe_power.record
 path.rename(path.with_suffix('.applied.json'))



def apply_initialized_smem_heap(g):
 path=PLAN.with_name('live-initialized-smem-4b.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_R3
 u=g['u']
 if g['kernel_instruction_estimate']!=3381848013 or u.reg_read(UC_ARM_REG_PC)!=0x81717040 or g.get('cold_smem') is None or g['cold_smem'].record.get('reads')!=0 or g['cold_smem'].record.get('initialized')!=0 or g.get('kernel_debug_events'):raise ValueError('Initialized SMEM replay boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R3),False,4).get('physical_address')!='0x800000c0':raise ValueError('Initialized SMEM mapping mismatch')
 from qcom_smem_heap import SmemHeap,BASE
 regions=[(a,b) for a,b,_ in u.mem_regions() if a<BASE+0x100000 and BASE<=b]
 if regions!=[(BASE,BASE+4095)] or (BASE,BASE+4096) not in u._checkpoint_mmio:raise ValueError('Initialized SMEM overlap')
 before=(architectural_state(u),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 m=SmemHeap();u.mem_unmap(BASE,4096);u._checkpoint_mmio.pop((BASE,BASE+4096));u.mmio_map(BASE,0x100000,m.read,None,m.write,None);g['cold_smem']=m;g['out']['cold_smem']=m.record
 assert before==(architectural_state(u),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 g['out']['initialized_smem_profile']=dict(replay_count=g['kernel_instruction_estimate'],heap_bytes=m.limit,scope=m.record['scope'],guest_cpu_and_clock_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))


def apply_4b_replay_platform(g):
 path=PLAN.with_name('live-4b-replay-platform.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_R2,UC_ARM_REG_R3
 u=g['u'];m=g['mmcc_model'];gcc=g['gcc_config_model'];clock=g['instruction_clock'].now
 if g['kernel_instruction_estimate']!=3383731940 or u.reg_read(UC_ARM_REG_PC)!=0x8174c282 or u.reg_read(UC_ARM_REG_R3)!=0xff000000 or g.get('slimbus_config') is not None or g.get('kernel_debug_events'):raise ValueError('Replay platform boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R2)+0x210,True,4).get('physical_address')!='0x28080210':raise ValueError('Replay platform mapping mismatch')
 if m.registers[8]&((1<<5)|(1<<13)|(1<<16)) or any(m.registers[o]&5 for o in (0x98,0x104,0x110)) or any(m.registers.get(o,0)&0x100 for o in (0x198,0x19c,0x1a0)):raise ValueError('Replay clocks/power already active')
 if any(getattr(m,n,None) is not None for n in ('ijpeg_clock','vfe_clock','vpe_clock','aux_ahb_clocks','ijpeg_power','vfe_power','vpe_power')) or getattr(gcc,'qup_apps',None) is not None:raise ValueError('Replay duplicate models')
 if any(gcc.values.get(o,0) for o in (*range(0x29c8,0x2b29,0x20),*range(0x29cc,0x2b2d,0x20))):raise ValueError('Replay QUP config nonzero')
 from qcom_slimbus_config import SlimbusConfig,BASE
 if any(a<BASE+8192 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('Replay SLIMbus overlap')
 before=(architectural_state(u),g['kernel_instruction_estimate'],clock())
 bus=SlimbusConfig()
 from slimbus_disabled_pgd import DisabledPgd
 bus.pgd=DisabledPgd();bus.record['pgd']=bus.pgd.record
 u.mmio_map(BASE,4096,bus.read,None,bus.write,None);u.mmio_map(BASE+4096,4096,bus.read_high,None,bus.write_high,None);g['slimbus_config']=bus;g['out']['slimbus_config']=bus.record
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__;type(m).access.__globals__['MASKS']=source.MASKS
 from mmcc_ijpeg_clock import IjpegClock
 from mmcc_vfe_clock import VfeClock
 from mmcc_vpe_clock import VpeClock
 for name,cls in (('ijpeg_clock',IjpegClock),('vfe_clock',VfeClock),('vpe_clock',VpeClock)):
  obj=cls(m.registers,clock,m.pll_model,gcc.pll_model.vote_backend);setattr(m,name,obj);m.record[name]=obj.record
 from mmcc_ijpeg_ahb_clock import IjpegAhbClock
 from mmcc_vfe_ahb_clock import VfeAhbClock
 from mmcc_vpe_ahb_clock import VpeAhbClock
 m.aux_ahb_clocks={name:cls(clock) for name,cls in (('ijpeg',IjpegAhbClock),('vfe',VfeAhbClock),('vpe',VpeAhbClock))};m.record['aux_ahb_clocks']={k:v.record for k,v in m.aux_ahb_clocks.items()}
 source=importlib.reload(__import__('mmcc_footswitch_status'));type(m.power_model).status.__code__=source.FootswitchStatus.status.__code__
 from mmcc_ijpeg_power import IjpegPower
 from mmcc_vfe_power import VfePower
 from mmcc_vpe_power import VpePower
 for name,short,cls in (('ijpeg_power','jpeg',IjpegPower),('vfe_power','vfe',VfePower),('vpe_power','vpe',VpePower)):
  obj=cls(m.registers,clock);setattr(m,name,obj);setattr(m.power_model,short,obj);m.record[name]=obj.record
 importlib.reload(__import__('mmcc_reset_lines'))
 from gcc_qup_apps import QupApps
 source=importlib.reload(__import__('donor_gcc_config'))
 for name in ('read','write'):getattr(type(gcc),name).__code__=getattr(source.GccConfig,name).__code__
 gcc.qup_apps=QupApps(gcc.values,clock,gcc.pll_model.vote_backend);gcc.record['qup_apps']=gcc.qup_apps.record
 assert before==(architectural_state(u),g['kernel_instruction_estimate'],clock())
 g['out']['early_replay_platform']=dict(count=g['kernel_instruction_estimate'],scope='Reinstalled previously tested clock/power and disabled SLIMbus models before requests; all were disabled, no guest success/count patched')
 path.rename(path.with_suffix('.applied.json'))


def finish_4b_replay_platform(g):
 path=PLAN.with_name('live-4b-replay-platform-finish.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model'];gcc=g['gcc_config_model'];clock=g['instruction_clock'].now
 if g['kernel_instruction_estimate']!=3383731940 or u.reg_read(UC_ARM_REG_PC)!=0x8174c282 or g.get('kernel_debug_events') or g.get('slimbus_config') is None or any(getattr(m,n,None) is None for n in ('ijpeg_clock','vfe_clock','vpe_clock','aux_ahb_clocks')):raise ValueError('Replay finish phase mismatch')
 if any(getattr(m,n,None) is not None for n in ('ijpeg_power','vfe_power','vpe_power')) or getattr(gcc,'qup_apps',None) is not None:raise ValueError('Replay finish duplicate')
 before=(architectural_state(u),g['kernel_instruction_estimate'],clock())
 module=__import__('mmcc_mdp_power');old=module.MdpPower;source=importlib.reload(module);old.__init__.__code__=source.MdpPower.__init__.__code__;old.control_offset=0x190
 from mmcc_ijpeg_power import IjpegPower
 from mmcc_vfe_power import VfePower
 from mmcc_vpe_power import VpePower
 for name,short,cls in (('ijpeg_power','jpeg',IjpegPower),('vfe_power','vfe',VfePower),('vpe_power','vpe',VpePower)):
  obj=cls(m.registers,clock);setattr(m,name,obj);setattr(m.power_model,short,obj);m.record[name]=obj.record
 importlib.reload(__import__('mmcc_reset_lines'))
 from gcc_qup_apps import QupApps
 source=importlib.reload(__import__('donor_gcc_config'))
 for name in ('read','write'):getattr(type(gcc),name).__code__=getattr(source.GccConfig,name).__code__
 gcc.qup_apps=QupApps(gcc.values,clock,gcc.pll_model.vote_backend);gcc.record['qup_apps']=gcc.qup_apps.record
 assert before==(architectural_state(u),g['kernel_instruction_estimate'],clock())
 g['out']['early_replay_platform']=dict(count=g['kernel_instruction_estimate'],scope='Previously tested disabled clock/power and SLIMbus models installed before requests; restored MdpPower constructor generalized to subclass offset; CPU/count unchanged')
 path.rename(path.with_suffix('.applied.json'))


def apply_4b_bam_before_use(g):
 path=PLAN.with_name('live-4b-bam-before-use.json')
 if not path.exists():return
 from slimbus_bam_config import SlimbusBam,BASE
 from slimbus_pending_rx import PendingRx
 u=g['u'];count=g['kernel_instruction_estimate']
 if not 3500000000<=count<3628008506 or g.get('kernel_debug_events') or g.get('slimbus_config') is None or hex(BASE) in g['cold_bam_models']:raise ValueError('Pre-use BAM replay state mismatch')
 if any(a<BASE+8192 and BASE<b for a,b in g['demand_ram'].ranges) or any(a<BASE+8192 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('Pre-use BAM overlap')
 before=(architectural_state(u),count,g['instruction_clock'].now())
 m=SlimbusBam();assert m.profile['ees']==4 and not m.record['accesses']
 m.dma_backend=PendingRx(u,m);m.record['pending_rx']=m.dma_backend.record
 u.mmio_map(BASE,8192,m.read,None,m.write,None);g['cold_bam_models'][hex(BASE)]=m;g['out']['slimbus_bam_config']=m.record
 assert before==(architectural_state(u),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 g['out']['replay_preuse_bam']=dict(count=count,scope='Prior tested16-pipe/four-EE BAM and bounded pending-only RX installed before first access; no data or IRQ/completion fabricated')
 path.rename(path.with_suffix('.applied.json'))


def apply_l2_aux_selection(g):
 path=PLAN.with_name('live-l2-aux-select-4b.json')
 if not path.exists():return
 u=g['u'];m=g['rpm_model']
 if g['kernel_instruction_estimate']!=3752590602 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=3 or getattr(m,'l2_aux_select',None) is not None or g.get('kernel_debug_events'):raise ValueError('L2 AUX pending store mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x2011028':raise ValueError('L2 AUX mapping mismatch')
 before=(architectural_state(u),device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 source=importlib.reload(__import__('qcom_rpm_model'))
 for name in ('ipc_read','ipc_write'):getattr(type(m),name).__code__=getattr(source.RpmModel,name).__code__
 assert before==(architectural_state(u),device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 from apcs_l2_aux_select import L2AuxSelect
 m.l2_aux_select=L2AuxSelect();m.record['l2_aux_select']=m.l2_aux_select.record
 path.rename(path.with_suffix('.applied.json'))


def apply_l2_hfpll(g):
 path=PLAN.with_name('live-l2-hfpll-4b.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model']
 if g['kernel_instruction_estimate']!=3752590834 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or u.reg_read(UC_ARM_REG_R1)!=0x85cd5c04 or getattr(m,'l2_hfpll',None) is not None or m.values.get(0x3400,0)!=0 or g.get('kernel_debug_events'):raise ValueError('L2 HFPLL boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x903400':raise ValueError('L2 HFPLL mapping mismatch')
 source=importlib.reload(__import__('donor_gcc_config'))
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(source.GccConfig,name).__code__
 from gcc_l2_hfpll import L2Hfpll
 m.l2_hfpll=L2Hfpll(m.values,g['instruction_clock'].now);m.record['l2_hfpll']=m.l2_hfpll.record
 path.rename(path.with_suffix('.applied.json'))


def apply_l2_analog_bit4(g):
 path=PLAN.with_name('live-l2-analog-bit4-4b.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model']
 if g['kernel_instruction_estimate']!=3752590932 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or u.reg_read(UC_ARM_REG_R1)!=0x400000 or 0x33e0 in m.values or m.l2_hfpll.registers[0x3400]!=0 or g.get('kernel_debug_events'):raise ValueError('L2 analog configuration mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x9033e0':raise ValueError('L2 analog mapping mismatch')
 m.access.__func__.__globals__['MASKS'][0x33e0]=0x10;m.values[0x33e0]=0;m.record['configuration_masks']['0x33e0']='0x10'
 g['out']['l2_analog_bit4']=dict(count=g['kernel_instruction_estimate'],scope='Donor RVA1f1b8..1f1d6 bit4-only latch atGCC33e0, explicit virtual initial0. Physical bit identity unconfirmed; no lock/frequency/readiness effect.')
 path.rename(path.with_suffix('.applied.json'))


def apply_l2_donor_droop(g):
 path=PLAN.with_name('live-l2-donor-droop-4b.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model'].l2_hfpll
 if g['kernel_instruction_estimate']!=3752590956 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x100c000 or m.registers[0x3400]!=0 or m.registers[0x3408]!=44 or g.get('kernel_debug_events'):raise ValueError('L2 donor droop boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x903414':raise ValueError('L2 donor droop mapping mismatch')
 source=importlib.reload(__import__('gcc_l2_hfpll'))
 for name in ('valid','write'):getattr(type(m),name).__code__=getattr(source.L2Hfpll,name).__code__
 m.record['scope']=source.__doc__
 path.rename(path.with_suffix('.applied.json'))


def apply_l2_hfpll_status(g):
 path=PLAN.with_name('live-l2-hfpll-status-4b.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model'].l2_hfpll
 if g['kernel_instruction_estimate']!=3752594715 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or m.registers[0x3400]!=6 or m.lock_at is None or g.get('kernel_debug_events'):raise ValueError('L2 HFPLL status boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x903420':raise ValueError('L2 HFPLL status mapping mismatch')
 source=importlib.reload(__import__('gcc_l2_hfpll'))
 for name in ('owns','read','write'):getattr(type(m),name).__code__=getattr(source.L2Hfpll,name).__code__
 m.record['scope']=source.__doc__
 path.rename(path.with_suffix('.applied.json'))


def apply_gfx3d_ahb_4b(g):
 path=PLAN.with_name('live-gfx3d-ahb-4b.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3879263653 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x74053628 or m.registers[8]!=0x74053620 or 'gfx3d' in m.aux_ahb_clocks or g.get('kernel_debug_events'):raise ValueError('GFX3D AHB pending gate mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000008':raise ValueError('GFX3D AHB mapping mismatch')
 from mmcc_gfx3d_ahb_clock import Gfx3dAhbClock
 obj=Gfx3dAhbClock(g['instruction_clock'].now);m.aux_ahb_clocks['gfx3d']=obj;m.record['aux_ahb_clocks']['gfx3d']=obj.record
 path.rename(path.with_suffix('.applied.json'))


def apply_vcodec_core_4b(g):
 path=PLAN.with_name('live-vcodec-core-4b.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3879285846 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0xc0ff2004 or m.registers[0xf8]!=0xc0ff2000 or getattr(m,'vcodec_clock',None) is not None or g.get('kernel_debug_events'):raise ValueError('VCODEC clock boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x40000f8':raise ValueError('VCODEC clock mapping mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 from mmcc_vcodec_clock import VcodecClock
 m.vcodec_clock=VcodecClock(m.registers,g['instruction_clock'].now,m.pll_model,g['gcc_config_model'].pll_model.vote_backend);m.record['vcodec_clock']=m.vcodec_clock.record
 path.rename(path.with_suffix('.applied.json'))

def apply_vcodec_ahb_4b(g):
 path=PLAN.with_name('live-vcodec-ahb-4b.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3879295459 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x74053e28 or m.registers[8]!=0x74053628 or 'vcodec' in m.aux_ahb_clocks or g.get('kernel_debug_events'):raise ValueError('VCODEC AHB pending gate mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000008':raise ValueError('VCODEC AHB mapping mismatch')
 from mmcc_vcodec_ahb_clock import VcodecAhbClock
 obj=VcodecAhbClock(g['instruction_clock'].now);m.aux_ahb_clocks['vcodec']=obj;m.record['aux_ahb_clocks']['vcodec']=obj.record
 path.rename(path.with_suffix('.applied.json'))



def apply_gfx3d_power_4b(g):
 path=PLAN.with_name('live-gfx3d-power-4b.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3879309651 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x11f or m.registers.get(0x188)!=0x1f or getattr(m,'gfx3d_power',None) is not None or g.get('kernel_debug_events'):raise ValueError('GFX3D power checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000188':raise ValueError('GFX3D power mapping mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 power=importlib.reload(__import__('mmcc_footswitch_status'));type(m.power_model).status.__code__=power.FootswitchStatus.status.__code__
 from mmcc_gfx3d_power import Gfx3dPower
 m.gfx3d_power=Gfx3dPower(m.registers,g['instruction_clock'].now);m.power_model.gfx3d=m.gfx3d_power;m.record['gfx3d_power']=m.gfx3d_power.record
 path.rename(path.with_suffix('.applied.json'))


def apply_rot_vdc_power_4b(g):
 path=PLAN.with_name('live-rot-vdc-power-4b.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3879311868 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x11f or m.registers.get(0x18c)!=0x1f or m.registers.get(0x194)!=0xf or getattr(m,'extra_power',None) is not None or g.get('kernel_debug_events'):raise ValueError('ROT/VDC power checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x400018c':raise ValueError('ROT power mapping mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));type(m).access.__code__=source.MmccConfig.access.__code__
 power=importlib.reload(__import__('mmcc_footswitch_status'));type(m.power_model).status.__code__=power.FootswitchStatus.status.__code__
 from mmcc_rot_power import RotPower
 from mmcc_vcodec_power import VcodecPower
 m.extra_power={'rot':RotPower(m.registers,g['instruction_clock'].now),'vdc':VcodecPower(m.registers,g['instruction_clock'].now)}
 m.power_model.extra={7:m.extra_power['rot'],3:m.extra_power['vdc']};m.record['extra_power']={k:v.record for k,v in m.extra_power.items()}
 path.rename(path.with_suffix('.applied.json'))


def apply_multimedia_reset_lines_4b(g):
 path=PLAN.with_name('live-multimedia-reset-lines-4b.json')
 if not path.exists():return
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=3879314148 or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x80 or m.registers[0x208]!=0 or g.get('kernel_debug_events'):raise ValueError('Multimedia reset boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000208':raise ValueError('Multimedia reset mapping mismatch')
 source=importlib.reload(__import__('qcom_mmcc_config'));m.access.__func__.__globals__['MASKS'].update({o:source.MASKS[o] for o in (0x208,0x20c,0x210)})
 importlib.reload(__import__('mmcc_reset_lines'))
 path.rename(path.with_suffix('.applied.json'))


def apply_debug_notification_budget_4250m(g):
 path=PLAN.with_name('live-debug-notification-budget-4250m.json')
 if not path.exists():return
 from armv7_mmu import debug_read
 from unicorn.arm_const import UC_ARM_REG_R2,UC_ARM_REG_R12
 u=g['u'];events=g['debug_notification_events'];fn=g['debug_notification_invalid']
 if g['kernel_instruction_estimate']!=4018111229 or u.reg_read(UC_ARM_REG_PC)!=0x80c3654a or u.reg_read(UC_ARM_REG_R2)!=3 or u.reg_read(UC_ARM_REG_R12)!=3 or len(events)!=256 or g.get('kernel_debug_events'):raise ValueError('Debug notification budget checkpoint mismatch')
 if debug_read(u,0x80c36548,8)!=bytes.fromhex('9446fddefede7047') or fn.__globals__ is not g or fn.__closure__ or fn.__code__.co_consts.count(256)!=1:raise ValueError('Unreviewed debug notification observer')
 import hashlib
 if hashlib.sha256(json.dumps(events,sort_keys=True,separators=(',',':')).encode()).hexdigest()!='9bc2a95ae0a93163b7b6b8b0ac3f03a3dd9e43a5a37b736bffcd4c4163a3bd70':raise ValueError('Notification history differs from reviewed233 symbol/22 print/one native UND events')
 before=(architectural_state(u),device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now(),list(events))
 fn.__code__=fn.__code__.replace(co_consts=tuple(1024 if c==256 else c for c in fn.__code__.co_consts))
 assert before==(architectural_state(u),device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now(),list(events))
 g['out']['debug_notification_host_budget']=dict(old_limit=256,new_limit=1024,checkpoint=g['kernel_instruction_estimate'],reviewed_events=len(events),scope='Finite host debugger-notification allowance only; instruction signatures/service checks unchanged, no guest bugcheck bypass or CPU/count change')
 path.rename(path.with_suffix('.applied.json'))


def apply_iommu_translation_4250m(g):
 path=PLAN.with_name('live-iommu-translation-4250m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_R3,UC_ARM_REG_R4
 u=g['u']
 if g['kernel_instruction_estimate']!=4036783105 or u.reg_read(UC_ARM_REG_PC)!=0x8a22b8c8 or u.reg_read(UC_ARM_REG_R3)!=1 or g.get('kernel_debug_events'):raise ValueError('IOMMU enable boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R4),True,4).get('physical_address')!='0x7800000':raise ValueError('IOMMU enable mapping mismatch')
 contexts={id(m):m for m in [g['iommu_context'],*g['iommu_contexts'].values()]}
 if any(m.registers[0]&1 or hasattr(m,'translation_backend') for m in contexts.values()):raise ValueError('IOMMU contexts already enabled/upgraded')
 from iommu_short_translation import ShortTranslation
 target=g['iommu_contexts'][0x7800000];test=ShortTranslation(u,target.registers);test.validate_enable(1)
 before=(architectural_state(u),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 source=importlib.reload(__import__('qcom_iommu_context'))
 for m in contexts.values():
  type(m).access.__code__=source.IommuContext.access.__code__;m.translation_backend=ShortTranslation(u,m.registers);m.record['translation_backend']=m.translation_backend.record
 assert before==(architectural_state(u),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 g['out']['iommu_translation_upgrade']=dict(count=g['kernel_instruction_estimate'],contexts=len(contexts),scope=test.record['scope'],guest_cpu_and_clock_unchanged=True)
 path.rename(path.with_suffix('.applied.json'))


def apply_vfe_capability_4250m(g):
 path=PLAN.with_name('live-vfe-capability-4250m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_R3
 u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=4037770633 or u.reg_read(UC_ARM_REG_PC)!=0x90cb6c66 or g.get('vfe_core') is not None or g.get('kernel_debug_events'):raise ValueError('VFE capability pending read mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R3),False,4).get('physical_address')!='0x4500000':raise ValueError('VFE capability mapping mismatch')
 from qcom_vfe_capability import VfeCapability,BASE
 if any(a<BASE+4096 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('VFE capability aperture overlap')
 before=(architectural_state(u),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 core=VfeCapability(m.aux_ahb_clocks['vfe'],m.vfe_power);u.mmio_map(BASE,4096,core.read,None,core.write,None);g['vfe_core']=core;g['out']['vfe_capability']=core.record
 import checkpoint_codec
 updated=importlib.reload(checkpoint_codec).device_fingerprints;device_fingerprints.__code__=updated.__code__
 assert before==(architectural_state(u),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 path.rename(path.with_suffix('.applied.json'))


def apply_qup9_reset_4250m(g):
 path=PLAN.with_name('live-qup9-reset-4250m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_R2,UC_ARM_REG_R3
 u=g['u'];gcc=g['gcc_config_model']
 if g['kernel_instruction_estimate']!=4039635183 or u.reg_read(UC_ARM_REG_PC)!=0x90cfae5a or u.reg_read(UC_ARM_REG_R3)!=1 or g.get('qup_controllers') or g.get('kernel_debug_events'):raise ValueError('QUP9 reset boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R2)+0xc,True,4).get('physical_address')!='0x1a18000c':raise ValueError('QUP9 mapping mismatch')
 from qcom_qup_controller import QupController
 base=0x1a180000
 if any(a<base+4096 and base<=b for a,b,_ in u.mem_regions()):raise ValueError('QUP9 overlap')
 m=QupController(9,g['instruction_clock'].now,gcc.gsbi_hclks.branches[9],gcc.qup_apps)
 u.mmio_map(base,4096,m.read,None,m.write,None);g['qup_controllers']={9:m};g['out']['qup_controllers']={9:m.record}
 import checkpoint_codec
 updated=importlib.reload(checkpoint_codec).device_fingerprints;device_fingerprints.__code__=updated.__code__
 path.rename(path.with_suffix('.applied.json'))


def apply_qup9_read_settle_4250m(g):
 path=PLAN.with_name('live-qup9-read-settle-4250m.json')
 if not path.exists():return
 m=g['qup_controllers'][9]
 if g['kernel_instruction_estimate']!=4039635183 or m.record['resets'] or m.initialized or g.get('kernel_debug_events'):raise ValueError('QUP9 pre-reset read update mismatch')
 source=importlib.reload(__import__('qcom_qup_controller'));type(m).read.__code__=source.QupController.read.__code__
 path.rename(path.with_suffix('.applied.json'))


def apply_qup3_12_reset_4250m(g):
 path=PLAN.with_name('live-qup3-12-reset-4250m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_R2,UC_ARM_REG_R3
 u=g['u'];gcc=g['gcc_config_model']
 if g['kernel_instruction_estimate']!=4040401096 or u.reg_read(UC_ARM_REG_PC)!=0x90cfae5a or u.reg_read(UC_ARM_REG_R3)!=1 or set(g['qup_controllers'])!={9} or g.get('kernel_debug_events'):raise ValueError('Additional QUP reset boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R2)+0xc,True,4).get('physical_address')!='0x1628000c':raise ValueError('QUP3 mapping mismatch')
 from qcom_qup_controller import QupController
 for index,base in ((3,0x16280000),(12,0x124a0000)):
  if any(a<base+4096 and base<=b for a,b,_ in u.mem_regions()):raise ValueError('Additional QUP overlap')
  m=QupController(index,g['instruction_clock'].now,gcc.gsbi_hclks.branches[index],gcc.qup_apps)
  u.mmio_map(base,4096,m.read,None,m.write,None);g['qup_controllers'][index]=m;g['out']['qup_controllers'][index]=m.record
 path.rename(path.with_suffix('.applied.json'))


def apply_sdcc2_empty_4250m(g):
 path=PLAN.with_name('live-sdcc2-empty-4250m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_R2,UC_ARM_REG_R1
 u=g['u']
 if g['kernel_instruction_estimate']!=4056174935 or u.reg_read(UC_ARM_REG_PC)!=0x856cc29c or u.reg_read(UC_ARM_REG_R1)!=0xc or g.get('sdcc_ports') or g.get('kernel_debug_events'):raise ValueError('SDCC2 pending read mismatch')
 if u.reg_read(UC_ARM_REG_R2)!=0x12180000:raise ValueError('SDCC2 physical read mismatch')
 from qcom_sdcc_empty import EmptySdcc
 base=0x12180000
 if any(a<base+4096 and base<=b for a,b,_ in u.mem_regions()):raise ValueError('SDCC2 overlap')
 m=EmptySdcc(g['instruction_clock'].now,g['gic_model']);u.mmio_map(base,4096,m.read,None,m.write,None);g['sdcc_ports']={2:m};g['out']['sdcc_ports']={2:m.record}
 source=importlib.reload(__import__('qcom_sdcc_idle'));type(g['sdcc_idle']).poll.__code__=source.SdccIdle.poll.__code__;g['sdcc_idle'].extra_hosts={2:m}
 gcc=g['gcc_config_model'];gcc.sdcc_ports={2:m};source=importlib.reload(__import__('donor_gcc_config'));type(gcc).write.__code__=source.GccConfig.write.__code__
 import checkpoint_codec
 updated=importlib.reload(checkpoint_codec).device_fingerprints;device_fingerprints.__code__=updated.__code__
 path.rename(path.with_suffix('.applied.json'))


def apply_outbound_ipc_4250m(g):
 path=PLAN.with_name('live-outbound-ipc-4250m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_R2,UC_ARM_REG_R3
 u=g['u'];m=g['rpm_model']
 if g['kernel_instruction_estimate']!=4059596192 or u.reg_read(UC_ARM_REG_PC)!=0x90d1e53a or u.reg_read(UC_ARM_REG_R3)!=8 or hasattr(m,'outbound_ipc') or g.get('kernel_debug_events'):raise ValueError('Outbound SMD IPC boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R2),True,4).get('physical_address')!='0x2011008':raise ValueError('Outbound IPC mapping mismatch')
 source=importlib.reload(__import__('qcom_rpm_model'));type(m).ipc_write.__code__=source.RpmModel.ipc_write.__code__
 from qcom_outbound_ipc import OutboundIpc
 m.outbound_ipc=OutboundIpc(g['instruction_clock'].now);m.record['outbound_ipc']=m.outbound_ipc.record
 path.rename(path.with_suffix('.applied.json'))
