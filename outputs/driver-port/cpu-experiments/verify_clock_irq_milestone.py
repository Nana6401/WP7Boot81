from pathlib import Path
import json,hashlib,shutil
folder=Path('outputs/driver-port/cpu-experiments');p=json.loads(Path('outputs/bootloader/analysis/efi-native-clock-init-milestone.json').read_text())
assert p['stop_reason']=='Native HAL clock initialization returned success (bounded milestone)'
events={e['function']:e for e in p['clock_initialization_events']};assert events['HalpTimerWaitForPhase0Interrupt']['returned'] and events['HalpTimerWaitForPhase0Interrupt']['result']=='0x1';assert events['HalpTimerInitializeClock']['returned'] and events['HalpTimerInitializeClock']['result']=='0x0'
assert not p['faults'] and not p['kernel_debug_events'];assert p['gic_register_model']['acknowledgements']==[18] and p['gic_register_model']['eois']==[18];assert len(p['timer_irq_delivery']['events'])==1
source=Path('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');assert hashlib.sha256(source.read_bytes()).hexdigest()=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
old=json.loads((folder/'timer-stall-fix-verification.json').read_text())['unmodified_input_hashes']
for name in ['HAL.DLL','HalExtQ8660Timers.dll']:assert hashlib.sha256((source.parent/name).read_bytes()).hexdigest()==old[name]
report=dict(passed=True,scope='Original donor HAL clock initialization and initial IRQ self-test under offline CPU/MMIO models; not a full OS boot or Lumia 800 validation',clock_results=p['clock_initialization_events'],irq_entry=p['timer_irq_delivery']['events'][0],gic_acknowledgements=[18],gic_eois=[18],no_bugcheck_or_emulator_fault=True,halted_intentionally_after_native_success=True,full_report='outputs/bootloader/analysis/efi-native-clock-init-milestone.json',input_kernel_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),instruction_accounting=p['timer_irq_delivery']['instruction_accounting'])
(folder/'clock-irq-milestone-verification.json').write_text(json.dumps(report,indent=2))
for name in ['probe_efi_entry.py','qcom_timer_model.py','gicv2_model.py','arm_irq_entry.py']:shutil.copy2(Path('work')/name,Path('outputs/bootloader/emulator')/name)
for name in ['qcom_timer_model.py','gicv2_model.py','arm_irq_entry.py','test_arm_irq_entry.py','test_timer_gic_routing.py','test_timer_irq_end_to_end.py','irq_vector_arm.s','irq_vector_thumb.s','timer_irq_fixture.s']:
 shutil.copy2(Path('work')/name,folder/name)
shutil.copytree('outputs/bootloader/analysis/kernel-driver-entry-evidence','outputs/bootloader/analysis/native-clock-init-entry-evidence',dirs_exist_ok=True)
(folder/'clock-irq-source-hashes.json').write_text(json.dumps({str(Path('work')/n):hashlib.sha256((Path('work')/n).read_bytes()).hexdigest() for n in ['probe_efi_entry.py','qcom_timer_model.py','gicv2_model.py','arm_irq_entry.py']},indent=2))
print('Verified: native phase-0 IRQ test=1; native HAL clock initialization=0; one IRQ18 acknowledged/completed; inputs unchanged')
