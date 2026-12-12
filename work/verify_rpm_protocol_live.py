"""Immutable evidence for the bounded RPM model and its retained-CPU validation."""
import json,hashlib,shutil,collections
from pathlib import Path
root=Path.cwd();analysis=root/'outputs/bootloader/analysis'
def read(name):return json.loads((analysis/name).read_text())
before=read('efi-wfi-continuation-long-20261119.json');installed=read('efi-rpm-installed-20261119.json')
edge_before=read('efi-rpm-gic-trigger-audit-20261119.json');edge_after=read('efi-rpm-gic-edge-installed-20261119.json')
done=read('efi-rpm-extended-validation-20261119.json');recovery=read('efi-rpm-edge-native-recovery-20261119.json')
keys=['kernel_stop_state','instruction_clock','bam_instances','gic_register_model','qcom_timer_model','faults','wfi_wait']
assert all(before[k]==installed[k] for k in keys)
assert all(edge_before[k]==edge_after[k] for k in keys+['rpm_model','gic_trigger_audit'])
assert edge_before['gic_trigger_audit']['edge']
m=done['rpm_model'];assert len(m['transactions'])==1 and m['transactions'][0]['selectors']==[3] and m['transactions'][0]['ack_words']=={'18':4}
assert m['control'][:3]==[3,0,1] and not any(m['control'][3:]) and m['clock_votes']['1']['rpm_control']==4
clears=[a for a in m['accesses'] if a['operation']=='write' and a['offset']=='0x43c' and a['value']==0]
assert clears and recovery['gic_register_model']['eois'].count(51)==recovery['gic_register_model']['acknowledgements'].count(51)
assert done['gic_register_model']['acknowledgements'].count(51)==edge_before['gic_register_model']['acknowledgements'].count(51)
assert done['faults']==before['faults'] and not done['kernel_debug_events']
kernel=root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe';kh=hashlib.sha256(kernel.read_bytes()).hexdigest()
assert kh=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
archive=root/'outputs/bootloader/emulator/rpm-protocol-20261119';hashes=json.loads((archive/'sha256.json').read_text())
assert all(hashlib.sha256((root/'work'/name).read_bytes()).hexdigest()==digest for name,digest in hashes.items())
refs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'work/register-reference').glob('rpm-mirror-*') if p.suffix in ('.c','.h')}
proof=dict(passed=True,instructions=done['kernel_instruction_estimate'],stop=done['stop_reason'],virtual_time_ns=done['instruction_clock']['nanoseconds'],install_preserved_cpu_clock_and_devices=True,edge_install_preserved_cpu_clock_and_devices=True,guest_irq51_configuration=edge_before['gic_trigger_audit'],virtual_profile=m['profile'],native_rpm_transaction=m['transactions'][0],native_ack_clears=clears,all_request_and_ack_control_fields_clear=True,no_extra_irq51_after_edge_fix=True,historical_irq51_entries=edge_before['gic_register_model']['acknowledgements'].count(51),irq_counts=dict(collections.Counter(e['irq'] for e in done['timer_irq_delivery']['events'])),native_fault_events=len(done['translation_abort_delivery']['events']),host_fault_history_unchanged=True,guest_debug_events=done['kernel_debug_events'],kernel_sha256=kh,wfi_counts={k:v for k,v in done['wfi_wait'].items() if k!='events'},source_archive=str(archive),reference_hashes=refs,free_c_bytes=shutil.disk_usage('C:/').free,tests=['test_qcom_rpm_model: native donor version and queue-gate sequences with/without MMU, 22 resource/context cases, mismatch and transactional rejection','test_rpm_live_upgrade: bound callbacks and staged state preserved, consumption repair without replay','test_gic_edges: 272 configurable IRQs, level behavior and native deferred ACK clear','test_gicv2_model, test_timer_irq_end_to_end, test_timer_gic_routing passed','test_arm_wfi_wait: native wait/wake, pause and 1100-wake bounded history','test_live_probe_worker passed'],scope='Virtual RPM register/protocol model with logical clock/control votes; no donor RPM firmware execution, physical Lumia 800 power backend, full OS boot or flashable image')
target=root/'outputs/verification/rpm-protocol-native-proof-20261119.json';assert not target.exists();target.write_text(json.dumps(proof,indent=2));print('Saved',target)
print('Verified native transaction, queue consumption, edge recovery, kernel hash and archive; free GiB',round(proof['free_c_bytes']/2**30,2))
