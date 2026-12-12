from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
guard=json.loads((root/'outputs/verification/current-storage-guard.json').read_text())
control=Path(guard['live_control_directory']);status=json.loads((control/'status.json').read_text())
text='''# Current handoff - fresh CPU recovery, 20 November 2026

The user explicitly resumed work. Old worker PID 5700 no longer exists. Its saved paused JSON is historical and cannot restore RAM. The cause of exit is unknown. Its 1,420,088,242 count is not the current CPU count.

A NEW worker is running under storage monitoring. Authoritative session/control data comes from outputs/verification/current-storage-guard.json. Use work/live_probe_command.py status and work/check_active_probe_progress.py for current progress. Initial new-CPU snapshot: outputs/bootloader/analysis/efi-cold-platform-initial-20261120.json, 4,000,036 estimated kernel instructions; kernel base 0x80c08000. The new CPU is counted from zero. A 1.75 billion block-estimate guard is installed. A bounded continuation batch was started.

The opt-in --donor-virtual-platform cold profile reserves GCC PA 0x00900000..0x00903fff BEFORE EFI allocation and uses direct MMIO instead of the old collision/accessor accommodation. It installs strict ADM, five BAM instances, RPM/MPM, finite MMCC/GCC configuration and disabled LCC configuration scenarios. TSENS starts disabled with explicitly synthetic ADC inputs. Unsupported operations stop. No diagnostic RPM kick is installed. WFI handling and compact/target-bounded observation are installed at kernel entry. These remain synthetic donor-platform controls, not physical Lumia 800 support.

Tests passed: test_donor_virtual_platform.py (the actual compiled EFI allocator excludes GCC collision; native direct MMIO; no fabricated RPM IRQ/transaction; process health), test_target_mmcc.py, test_live_kernel_runtime.py, and syntax compilation. The CLI checks worker process existence instead of trusting a stale paused file. Historical guard is preserved as outputs/verification/lost-worker-storage-guard-20261120.json.

Historical reports: MMCC-SDC-CONTINUATION-20261119.md, mmcc-sdc-paused-proof-20261119.json, THERMAL-RPM-MPM-CONTINUATION-20261119.md. Preserve all firmware/device backups. Do not materialize another donor disk. Instruction counts do not establish full boot. Reports still do not serialize RAM; closing/rebooting loses the new live state too.
'''
text+='\nSession at this update: '+str(guard['session_directory'])+'\nWorker PID: '+str(guard['child_pid'])+'\nObserved status: '+json.dumps(status)+'\n'
(root/'outputs/verification/CURRENT-HANDOFF-20261119.md').write_text(text,encoding='utf-8')
print(json.dumps(status))
