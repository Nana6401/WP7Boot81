from pathlib import Path
import json,hashlib,shutil
folder=Path('outputs/driver-port/cpu-experiments');r=json.loads(Path('outputs/bootloader/analysis/efi-qcom-percpu-timers-experiment.json').read_text());q=r['qcom_timer_model'];events=q['stall_events'];assert events and all(e['returned'] for e in events);assert any(e['requested_microseconds']==1250000 for e in events);assert q['banks']['0x208a000']['reads']>0;assert not r['faults']
assert json.loads((folder/'native-hal-stall-tests.json').read_text())['cases'][0]['original_stall_returned'] is False
assert json.loads((folder/'native-hal-stall-tests.json').read_text())['cases'][1]['original_stall_returned'] is True
kernel=Path('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');assert hashlib.sha256(kernel.read_bytes()).hexdigest()=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
pefiles=['HAL.DLL','HalExtQ8660Timers.dll'];hashes={name:hashlib.sha256((kernel.parent/name).read_bytes()).hexdigest() for name in pefiles}
report=dict(original_timer_stall_fixed_in_emulator=True,scope='Donor-platform MMIO model; no physical Lumia 800 validation or complete OS boot',native_waits=events,mmio_banks=q['banks'],native_counter_read_count=q['reads'],negative_and_positive_native_controls='native-hal-stall-tests.json',correction='The old raw timer value was frozen at nonzero 19535c22; computed elapsed time was zero, rather than every raw read being zero.',next_blocker=dict(bugcheck='5C/110',function='HalpTimerInitializeClock / phase-0 interrupt self-test',limitation='GIC register state is modeled but no timer IRQ is injected into the CPU'),full_report='outputs/bootloader/analysis/efi-qcom-percpu-timers-experiment.json',unmodified_input_hashes=dict(ntoskrnl=hashlib.sha256(kernel.read_bytes()).hexdigest(),**hashes))
(folder/'timer-stall-fix-verification.json').write_text(json.dumps(report,indent=2))
for name in ['qcom_timer_model.py','gicv2_model.py','test_qcom_timer_model.py','test_gicv2_model.py','test_native_qcom_timer.py','test_native_hal_stall.py','test_mmio_alias_hook.py']:
 shutil.copy2(Path('work')/name,folder/name)
for name in ['probe_efi_entry.py','qcom_timer_model.py','gicv2_model.py']:shutil.copy2(Path('work')/name,Path('outputs/bootloader/emulator')/name)
shutil.copytree('outputs/bootloader/analysis/kernel-driver-entry-evidence','outputs/bootloader/analysis/qcom-timer-fix-entry-evidence',dirs_exist_ok=True)
print('Verified native 1.25-second HAL wait returned; next stop is phase-0 clock interrupt initialization')
