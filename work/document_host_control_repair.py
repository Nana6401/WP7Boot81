import json,hashlib,shutil
from pathlib import Path
from control_files import read_json
ROOT=Path(__file__).resolve().parents[1]
guard=read_json(ROOT/'outputs/verification/current-storage-guard.json');control=Path(guard['live_control_directory']);status=read_json(control/'status.json')
old_path=ROOT/'outputs/bootloader/analysis/efi-native-target-20261120-e1839d26-0002.json';old=read_json(old_path)
archive=ROOT/'outputs/bootloader/emulator/native-observer-control-repair-20261120';archive.mkdir(exist_ok=True)
files=['native_block_observer.c','native_block_observer.py','native_block_observer.dll','native_block_observer.pdb','live_kernel_runtime.py','live_probe_worker.py','live_probe_command.py','control_files.py','run_monitored_probe.py','continue_live_to_target.py','donor_virtual_platform.py','probe_efi_entry.py','retire_alignment_observers.py','test_native_block_observer.py','test_entry_observer_retirement.py','test_retire_alignment_observers.py','test_control_file_race.py','test_worker_host_error_retention.py','test_storage_guard_failure.py','restart_after_control_repair.py','document_host_control_repair.py']
hashes={}
for f in files:
 source=ROOT/'work'/f;destination=archive/f;digest=hashlib.sha256(source.read_bytes()).hexdigest()
 if destination.exists():assert hashlib.sha256(destination.read_bytes()).hexdigest()==digest
 else:shutil.copy2(source,destination)
 hashes[f]=digest
(archive/'sha256.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
proof=dict(scope='Host instrumentation/control reliability repair; not a new phone-kernel result',historical_last_successful_count=old['kernel_instruction_estimate'],historical_host_faults=len(old['faults']),historical_guest_debug_events=old['kernel_debug_events'],historical_worker_exit_code=1,historical_ram_lost=True,exact_exit_trigger_unknown=True,diagnostic_log_deleted_by_legacy_supervisor=True,reproduced_windows_control_file_sharing_race=True,bounded_atomic_read_write_retries=True,host_error_path_preserves_live_cpu=True,failed_logs_now_preserved=True,fixture_retained_state_resume=dict(before=20,after=10020,r0_before=10,r0_after=5010,sentinel='KEEP'),native_observer_dll_sha256=hashes['native_block_observer.dll'],native_observer_tests=read_json(ROOT/'outputs/verification/native-block-observer-tests-20261120.json'),new_worker_pid=guard['child_pid'],new_session=guard['session_directory'],new_status=status,new_cpu_count_starts_at_zero=True,source_archive=str(archive),tests_passed=['test_control_file_race.py','test_worker_host_error_retention.py','test_storage_guard_failure.py','test_live_probe_worker.py','test_storage_guard.py','test_native_block_observer.py','test_entry_observer_retirement.py','test_retire_alignment_observers.py'])
(ROOT/'outputs/verification/host-control-repair-proof-20261120.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
text='''# Host-control repair and continued replay - 20 November 2026

The previous fresh CPU reached **916,206,059 estimated instructions** with no host memory-fault record or guest debug stop in its last completed snapshot. The worker then exited with code 1, after two successful adapter-control responses and before a queued snapshot. Its supervisor incorrectly deleted the diagnostic log because an earlier valid report existed. That CPU/RAM state was lost. The exact exit trigger cannot be established from the surviving evidence.

A Windows sharing race was reproduced independently: replacing or reading the control status file can raise PermissionError while a reader has it open. This is a plausible failure mechanism, not proof of the actual exit cause. The host control repair adds bounded retries, atomic UTF-8 JSON publication, idempotent completed-command handling, and an outer host-error path that retains the CPU instead of exiting. The supervisor now retains stdout logs on failed workers even when an earlier report exists, and reports failure explicitly.

The sustained-lock test forced a control publication failure, observed host_error with the worker alive, and resumed that SAME native fixture CPU from 20 to 10,020 instructions: R0 advanced from 10 to 5,010 and RAM sentinel KEEP survived. Existing worker resume/pause/reload/report tests and storage-floor tests also passed.

## Host observation optimization

A small compiled C observer replaces Python block accounting while using the same Unicorn TB instruction counts, Thumb-state cache keys, declared instruction clock, and 32-block IRQ/pause/watchdog cadence. Its native callback never writes guest registers or memory. An exact source/SDK-verified, permanently no-op kernel-entry detector is retired after entry. Tests compared registers, RAM, traces, counts, fractional clock state, target/pause/watchdog stops, IRQ bounds, ARM/Thumb switching, faults, clock-dependent MMIO, and native timer acknowledge/rearm/EOI/return. A nonzero-count/cache handoff and cache export passed. The small-loop benchmark speed ratio is not an actual OS performance claim.

The first live optimized interval advanced both the estimate and 1 GHz clock by exactly 16,000,079 with no wait advances. No instruction count was reset, added or invented. Alignment-observer cleanup affects diagnostic observers only; it does not turn faults into completed retries or supply guest results.

## Current run

Another explicitly NEW CPU is now replaying with the repaired worker and native observer enabled from kernel entry. The old 1,420,088,242 and 916,206,059 counts are historical and must not be added to the current count. The automatic controller continues only clean bounded batches, stops on host/guest errors or explicit pause, and retains the existing 1.75 billion estimated-instruction guard. It never restarts a CPU or bypasses a stop.

The retained FFU is read directly, all firmware/device backups remain untouched, and the 8 GiB storage floor remains active. No full boot, physical Lumia 800 driver port or flashable ROM has been achieved. Reports still are NOT restorable RAM snapshots; an external process kill/reboot can still lose the live state. Current control location is always obtained from outputs/verification/current-storage-guard.json.

Source/tests/DLL archive: outputs/bootloader/emulator/native-observer-control-repair-20261120/sha256.json. Evidence: outputs/verification/host-control-repair-proof-20261120.json.
'''
(ROOT/'outputs/verification/HOST-CONTROL-REPAIR-20261120.md').write_text(text+'\nObserved new status:\n\n'+json.dumps(status,indent=2)+'\n',encoding='utf-8')
handoff='''# Current handoff - live repaired replay, 20 November 2026

The user asked to continue beyond the former billion-instruction stage. A new CPU is actively replaying toward the installed 1.75 billion estimated-instruction guard. Read HOST-CONTROL-REPAIR-20261120.md first. Do not present old counts as current.

Previous CPU PID 13916 reached 916,206,059, then exited with code 1. Its RAM is lost; exact trigger unknown because the legacy supervisor deleted its failed-run log. A Windows sharing race was reproduced and the worker/control/supervisor reliability fixes were tested, including retained native CPU/RAM across a forced host publication error.

The current CPU starts at zero, using --donor-virtual-platform and --native-block-observer from kernel entry. Native C observation changes no guest code, result or clock rate. Normal batches continue through work/continue_live_to_target.py; non-normal stops require investigation. Do not restart a live CPU. Stop/pause at the requested 1.75 billion guard or explicit user request. Preserve all backup images; use direct FFU and the existing 8 GiB storage floor.

Reports are not serialized RAM. The current guard/status and bounded progress log are authoritative. Historical last report: outputs/bootloader/analysis/efi-native-target-20261120-e1839d26-0002.json. Current implementation/evidence: outputs/verification/host-control-repair-proof-20261120.json and outputs/bootloader/emulator/native-observer-control-repair-20261120/sha256.json.
'''
handoff+='\nCurrent worker PID: '+str(guard['child_pid'])+'\nCurrent session: '+str(guard['session_directory'])+'\nStatus at update: '+json.dumps(status)+'\n'
(ROOT/'outputs/verification/CURRENT-HANDOFF-20261119.md').write_text(handoff,encoding='utf-8')
print(json.dumps(dict(worker=guard['child_pid'],status=status)))
