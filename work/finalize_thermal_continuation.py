"""Freeze source, plans and verified retained-CPU evidence for this continuation."""
import json,hashlib,shutil,collections
from pathlib import Path
root=Path.cwd();analysis=root/'outputs/bootloader/analysis'
def read(name):return json.loads((analysis/name).read_text())
start=read('efi-tsens-gcc-backing-audit-20261119.json');installed=read('efi-tsens-accessor-installed-20261119.json');final=read('efi-thermal-rpm-mpm-final-audited-20261119.json');kick_before=read('efi-rpm-control-bit4-installed-20261119.json');kick=read('efi-rpm-diagnostic-recovery-edge-20261119.json');recovered=read('efi-rpm-queued-control-recovered-20261119.json')
assert final['kernel_instruction_estimate']==1419717206 and final['faults'][-1]['address']=='0x4000210'
keys=['kernel_stop_state','instruction_clock','gic_register_model','rpm_model','bam_instances','faults','wfi_wait']
assert all(start[k]==installed[k] for k in keys)
assert start['gcc_alias_audit']==final['gcc_alias_audit']
assert not final['kernel_debug_events']
assert all(kick_before[k]==kick[k] for k in ['kernel_stop_state','instruction_clock','rpm_model','tsens_model','faults','timer_irq_delivery'])
assert len(recovered['rpm_model']['transactions'])==2 and recovered['rpm_model']['transactions'][1]['ack_words']=={'18':20}
mpm=final['rpm_model']['mpm'];assert mpm['notifications']==66 and mpm['request_words'][:2]==[0,0] and mpm['pending']==[0,0]
audit=final['kernel_wait_audit'];assert audit['checkpoint']==final['kernel_instruction_estimate']
worker=next(t for p in audit['processes'] for t in p['threads'] if t['address']=='0x823e4080');assert worker['current'] and worker['state']==2
source_kernel=root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe';kh=hashlib.sha256(source_kernel.read_bytes()).hexdigest();assert kh=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
dest=root/'outputs/bootloader/emulator/thermal-rpm-mpm-20261119';dest.mkdir(exist_ok=False)
names=['qcom_tsens.py','donor_gcc_bus.py','gcc_alias_control.py','live_irq_budget.py','kernel_wait_audit.py','diagnostic_rpm_kick.py','qcom_mpm_config.py','qcom_rpm_model.py','live_kernel_runtime.py','test_tsens_bus.py','test_live_irq_budget.py','test_diagnostic_rpm_kick.py','test_mpm_config.py','test_qcom_rpm_model.py','read_kernel_types.py','disassemble_qcpep.py','summarize_wait_audit.py','finalize_thermal_continuation.py']
hashes={}
for name in names:
 target=dest/name;shutil.copy2(root/'work'/name,target);hashes[name]=hashlib.sha256(target.read_bytes()).hexdigest()
refs=dest/'references';refs.mkdir()
for name in ['msm8960-tsens-mirror.c','msm-mpm-mirror.c','rpm-resources-mirror.c']:
 target=refs/name;shutil.copy2(root/'work/register-reference'/name,target);hashes['references/'+name]=hashlib.sha256(target.read_bytes()).hexdigest()
(dest/'sha256.json').write_text(json.dumps(hashes,indent=2))
plans=root/'outputs/verification/thermal-rpm-mpm-plans-20261119';plans.mkdir(exist_ok=False)
for name in ['live-tsens-plan.applied.json','live-tsens-status-plan.applied.json','live-irq-budget-plan.applied.json','live-kernel-wait-audit.applied.json','live-rpm-bit4-plan.applied.json','live-rpm-diagnostic-kick.applied.json','live-mpm-config-plan.applied.json','live-gcc-alias-plan.applied.json']:
 shutil.copy2(root/'work'/name,plans/name)
proof=dict(passed=True,start_instructions=start['kernel_instruction_estimate'],end_instructions=final['kernel_instruction_estimate'],stop=final['stop_reason'],next_fault=final['faults'][-1],kernel_sha256=kh,install_preserved_cpu_clock_and_devices=True,gcc_ram_backing_preserved=start['gcc_alias_audit'],tsens_profile=final['tsens_model']['profile'],tsens_reads=final['tsens_model']['reads'],tsens_writes=final['tsens_model']['writes'],sensor_model_limit='Conversion and masks only; active unmasked alarms stop for missing thermal IRQ backend',diagnostic_recovery=kick['diagnostic_rpm_kick'],recovery_preserved_cpu_ack_and_vote_state=True,native_rpm_transactions=final['rpm_model']['transactions'],previously_waiting_worker_now_current=True,worker_address=worker['address'],mpm=dict(profile=mpm['profile'],notifications=mpm['notifications'],request_words=mpm['request_words'],pending=mpm['pending'],committed=mpm['committed']),irq_counts=dict(collections.Counter(e['irq'] for e in final['timer_irq_delivery']['events'])),irq_budget=final['host_irq_budget'],native_fault_events=len(final['translation_abort_delivery']['events']),host_fault_records=len(final['faults']),guest_debug_events=final['kernel_debug_events'],virtual_time_ns=final['instruction_clock']['nanoseconds'],free_c_bytes=shutil.disk_usage('C:/').free,source_archive=str(dest),source_hashes=hashes,final_report=str(analysis/'efi-thermal-rpm-mpm-final-audited-20261119.json'),tests=['test_tsens_bus passed: timing/reset, ten channels, original accessors/MMU, backing-RAM preservation, original calibration and alarm rejection','test_live_irq_budget passed: positive and eight rejection cases, histories preserved','test_diagnostic_rpm_kick passed: positive and eight rejection cases plus four original donor ACK-filter cases','test_mpm_config passed: original 64-pin/66-notification init direct and MMU, clear/pending and armed-wake rejection','test_qcom_rpm_model passed: 28 resource/context cases and original donor version/queue/IRQ paths','test_rpm_live_upgrade, test_arm_wfi_wait and test_live_probe_worker passed'],scope='Offline synthetic sensor/protocol/configuration milestone with one explicit diagnostic recovery IRQ; no corrected physical memory map, complete power/wake backend, full boot or flashable ROM')
target=root/'outputs/verification/thermal-rpm-mpm-native-proof-20261119.json';assert not target.exists();target.write_text(json.dumps(proof,indent=2))
print('Saved proof',target);print('Archived source files',len(hashes),'current worker',worker['address'],'free GiB',round(proof['free_c_bytes']/2**30,2))
print('Sensor reads/writes',proof['tsens_reads'],proof['tsens_writes'],'IRQ counts',proof['irq_counts'],'native faults',proof['native_fault_events'])
