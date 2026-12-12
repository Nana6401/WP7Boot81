"""Record audited cold recovery evidence; no CPU commands or guest writes."""
import json,hashlib,shutil
from pathlib import Path
from process_health import process_alive
root=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
guard=read(root/'outputs/verification/current-storage-guard.json');control=Path(guard['live_control_directory']);status=read(control/'status.json')
assert process_alive(guard['child_pid']) is True
snapshot=root/'outputs/bootloader/analysis/efi-cold-map-reviewed-20261120.json';p=read(snapshot)
assert p['kernel_instruction_estimate']==132001760 and not p['faults'] and not p['kernel_debug_events']
review=p['cold_profile_review'];assert review['gcc_coverage_bytes']==16384 and not review['allocation_overlap']
assert review['actual_efi_allocations_checked']==36
kernel=root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe'
assert sha(kernel)=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
paths=['outputs/device-backup/lumia800-full-disk.img','outputs/firmware-backups/os-new.nb','outputs/firmware-backups/RM914_3058.50000.1425.0001_RETAIL_eu_euro2_218_01_452872_prd_signed.ffu']
assert [(root/f).stat().st_size for f in paths]==[15938355200,384663552,1674575872]
archive=root/'outputs/bootloader/emulator/cold-platform-recovery-20261120';archive.mkdir(exist_ok=True)
files=['probe_efi_entry.py','donor_virtual_platform.py','cold_profile_audit.py','donor_gcc_config.py','process_health.py','live_probe_command.py','live_kernel_runtime.py','live_instruction_target.py','run_monitored_probe.py','live_probe_worker.py','start_cold_recovery.py','qcom_adm_config.py','qcom_bam_control.py','qcom_rpm_model.py','qcom_mpm_config.py','qcom_tsens.py','qcom_mmcc_config.py','qcom_lcc_config.py','arm_wfi_wait.py','gicv2_model.py','compact_block_trace.py','test_donor_virtual_platform.py','test_cold_profile_audit.py','test_sdc_hwcg_family.py','document_cold_recovery.py']
hashes={}
for name in files:
 src=root/'work'/name;dest=archive/name
 if dest.exists():assert sha(dest)==sha(src),'Refusing to rewrite frozen source '+name
 else:shutil.copy2(src,dest)
 hashes[name]=sha(src)
(archive/'sha256.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
proof=dict(scope='Cold-start synthetic donor platform validation, not physical Lumia hardware support',historical_worker=5700,historical_cpu_state_lost=True,historical_estimate_not_restored=1420088242,new_worker=guard['child_pid'],new_cpu_counted_from_zero=True,audited_checkpoint=p['kernel_instruction_estimate'],snapshot=str(snapshot),snapshot_sha256=sha(snapshot),actual_map_review=review,kernel_base=p['kernel_entry']['image_base'],host_fault_records=len(p['faults']),native_fault_events=len(p['translation_abort_delivery']['events']),guest_debug_events=p['kernel_debug_events'],target=p['instruction_target'],source_kernel_sha256=sha(kernel),backup_sizes={f:(root/f).stat().st_size for f in paths},free_bytes=shutil.disk_usage(root).free,source_archive=str(archive),status_at_documentation=status,tests_passed=['test_donor_virtual_platform.py','test_cold_profile_audit.py','test_sdc_hwcg_family.py','test_target_mmcc.py','test_live_kernel_runtime.py','py_compile'])
(root/'outputs/verification/cold-platform-map-proof-20261120.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
text='''# Cold platform recovery - 20 November 2026

The old worker PID 5700 was absent when work resumed. Its saved paused status was stale; the cause of exit is unknown. The old 1,420,088,242-instruction CPU/RAM could not be restored from JSON. All new counts start at zero.

## Implemented and checked

1. Added an opt-in --donor-virtual-platform cold-start profile. GCC PA 0x00900000..0x00903fff is excluded from conventional memory BEFORE EFI allocation. These pages are Device/XN in the firmware identity tables and mapped through explicit MMIO callbacks. The former overlapping-RAM/accessor accommodation is not used in this new run.
2. Installed the tested ADM, five BAM, RPM/MPM, finite MMCC/GCC configuration and read-only LCC models from the beginning. WFI/timer waiting and the compact/target-bounded observer are installed at kernel entry. RPM begins with the current correct request-consumption/GIC edge behavior; no diagnostic IRQ kick is installed or replayed.
3. TSENS starts disabled. ADC inputs are an explicitly synthetic environment. Several clock register states/identities remain virtual scenarios. Unknown operations, clock status/lock, DMA submission and unsupported output enables still stop. This is not physical hardware validation.
4. Generalized the restricted SDC HWCG bit6 configuration to the five documented HCLK controls. Original native read/OR/store code passed for all five; output-enable bit4 remains rejected. The live extension preserved existing device, sensor, CPU and clock state.
5. The control CLI checks worker process existence and refuses commands to a dead worker. A historical paused file now appears as worker_unavailable instead of implying retained RAM. A fresh monitored worker was started using the retained FFU directly; no expanded donor disk was created.

## Audited milestone

The NEW CPU reached 132,001,760 estimated kernel instructions without a host memory fault record or guest debug stop. It delivered 144 native CPU faults at that checkpoint, including deliberate guest validation faults; this is not an assertion that every fault requires or completed a retry. The native kernel relocated to 0x80c08000.

The actual stopped EFI map and all 36 tracked EFI allocations were audited. All 16,384 GCC device bytes are type 11 MMIO, with zero allocation overlap. This proves the allocation collision was removed in this cold run; it does not prove the broader phone memory map is hardware-correct.

Snapshot: outputs/bootloader/analysis/efi-cold-map-reviewed-20261120.json. Proof: outputs/verification/cold-platform-map-proof-20261120.json. Current source archive: outputs/bootloader/emulator/cold-platform-recovery-20261120/sha256.json. The archived probe includes an additional early report-metadata assignment added after the initial worker launched; it does not alter guest execution. The active reload controller was refreshed at the reviewed checkpoint.

Tests passed: actual compiled EFI allocator collision exclusion and native MMIO; actual-map audit and overlap rejection; original donor SDC HWCG sequences for all five controllers; instruction-target/retention controls; live CPU/RAM continuation; syntax compilation. The 1.75 billion estimated-instruction guard is installed but has not been reached at this audited checkpoint. Translation-block accounting remains an estimate.

The original kernel hash and all three backup sizes were verified unchanged. The proof records free disk space. Preserve the worker to retain RAM: closing/rebooting still loses it, because JSON reports are not serialized emulator checkpoints. No phone was flashed, no host phone driver was changed, and no flashable ROM or full OS boot was produced.
'''
text+='\nWorker status when this report was written (a running worker may advance beyond its last checkpoint):\n\n'+json.dumps(status,indent=2)+'\n'
(root/'outputs/verification/COLD-PLATFORM-RECOVERY-20261120.md').write_text(text,encoding='utf-8')
print(json.dumps(dict(audited_checkpoint=proof['audited_checkpoint'],worker=proof['new_worker'],free_gib=round(proof['free_bytes']/1024**3,2),status=status['state'])))
