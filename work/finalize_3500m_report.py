"""Write the final handoff only after the actual target and fresh restore pass."""
import sys,json,hashlib,zipfile,shutil
from pathlib import Path
sys.path.insert(0,'work')
from control_files import read_json,atomic_json,atomic_text
root=Path.cwd();latest=read_json(root/'outputs/checkpoints/latest.json');proof=read_json(root/'outputs/verification/checkpoint-worker-restore.json');guard=read_json(root/'outputs/verification/current-storage-guard.json');control=Path(guard['live_control_directory']);state=read_json(control/'status.json')
assert state['state']=='paused' and state['estimated_kernel_instructions']>=3500000000 and (control/'pause.request').exists(),state
assert latest['count']==state['estimated_kernel_instructions']==proof['count'] and proof['passed'] and proof['checkpoint']['sha256']==latest['sha256']
p=Path(latest['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==latest['sha256']
with zipfile.ZipFile(p) as z:manifest=json.loads(z.read('manifest.json'))
source=p.with_suffix('.sources.zip')
with zipfile.ZipFile(source) as z:
 for name,digest in manifest['dependencies'].items():
  rel=Path(name).relative_to(root).as_posix();assert hashlib.sha256(z.read(rel)).hexdigest()==digest
report=read_json(root/'outputs/bootloader/analysis'/state['last_report'])
result=dict(target=3500000000,count=latest['count'],paused=True,checkpoint=latest,source_archive=str(source),source_archive_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),fresh_worker_restore=proof,stop=state['last_stop'],pc=state['pc'],last_report=state['last_report'],free_bytes=shutil.disk_usage(root).free,scope='Offline Unicorn simulation; user-mode execution observed; full boot and Lumia hardware compatibility unproven')
atomic_json(root/'outputs/verification/REBOOT-SAFE-3500M-20261208.json',result)
text=f'''# Reboot-safe pause at {latest['count']:,} estimated instructions

Target: 3,500,000,000. The offline Unicorn worker is paused at {state['pc']}; stop: {state['last_stop']}.

Checkpoint: [{p.name}]({p.as_posix()})

SHA-256: `{latest['sha256']}`. Matching source archive: [{source.name}]({source.as_posix()}). Both hashes and every archived dependency were verified. A separate fresh worker restored the CPU/MMU/VFP, RAM, clock and device fingerprints, started paused, executed no guest instructions and exited cleanly. The original worker remains paused.

## Changes in this continuation

- Recovered the 3,376,733,382 checkpoint after the old worker exited. Unsaved later progress was replayed; counters were not set forward. Fixed restore detection when Windows reused the old Python PID for the print spooler.
- Added bounded MSM IOMMU v0 context initialization for the observed multimedia blocks. Offset800 is context TLB invalidation in the older hardware layout, not SMMUv1 SMR. Disabled register latches, empty-TLB invalidation and fault clearing work; translation enable and V2P/DMA remain explicit blockers.
- Added GSBI3/9/12 protocol selection latches. Bases are documented in the saved devices-8960.c reference. No I2C/SPI/UART transfers or peripheral responses are supplied.
- Added cold SMEM heap input: uninitialized header, zero remaining capacity and unallocated items, with the donor item425 bound. This is a declared virtual no-peer scenario, not measured Lumia contents. No modem-ready or initialized flag is fabricated.
- Added observed SLIMbus interrupt-mask latches at210/410/610/1010. No audio, enumeration or message completion.
- Added timed ULPI viewport rising/falling interrupt-enable accesses and SET/CLEAR aliases. Completion requires the source clock and deasserted PHY reset; unknown PHY registers remain blockers. No cable/VBUS/USB transaction outcome is supplied.
- Extended exact VLD1.8 d0-d1 diagnosis and ordinary-RAM cross-page retry. The native guest handles page faults and repairs its own page tables; no PTE or load-result patches.

- Added T16 SP-relative word load/store decoding after a user stack page fault. Native user/SVC and ARM/Thumb-vector tests verify repaired accesses and unchanged SP.

## Validation

Six focused suites pass: IOMMU, GSBI, cold SMEM, SLIMbus masks, ULPI and existing USB configuration/reset. NEON tests pass 6 native retry cases and 32 cross-page load cases, plus 20 cross-page store regression cases. The 32 new native stack-relative retry cases also pass. Fresh-worker restoration of both the 3.424-billion checkpoint and this final checkpoint passed.

## Storage and preserved inputs

Free space at verification: {result['free_bytes']/1024**3:.2f} GiB. Storage monitoring was active throughout the recovered run. Closed IOMMU replay reports were compressed after verifying all member hashes:798,450,509 bytes became 25,410,554 bytes, recovering 773,039,955 bytes. See iommu-replay-archive-20261208.json for the archive index. Original phone full-disk image, Lumia520 FFU and RainbowMod os-new.nb remain preserved.

## Resume

Check work/live_probe_command.py status first. After reboot, use work/restore_latest_checkpoint.py with the bundled Python; it restores the latest saved CPU with its matching source files and starts paused under storage monitoring. The native 3.5-billion cap remains installed, so a later extension needs a guarded target update before resuming. Never start a second executing CPU or flash these simulation artifacts.

The instruction count is an emulation metric. User-mode demand paging was observed, but no GUI/full boot, phone boot, driver port or flashable replacement ROM was established.

Detailed state: REBOOT-SAFE-3500M-20261208.json. Restore proof: checkpoint-worker-restore.json. Latest run report: {state['last_report']}.
'''
path=root/'outputs/verification/REBOOT-SAFE-3500M-20261208.md';atomic_text(path,text)
handoff=root/'outputs/verification/CURRENT-HANDOFF-20261119.md';old=handoff.read_text(encoding='utf-8');atomic_text(handoff,f'Latest verified pause: {latest["count"]:,} estimated instructions (8 December 2026). See [the 3.5-billion reboot-safe report](REBOOT-SAFE-3500M-20261208.md). Worker paused; final fresh-worker restore passed; native target remains 3.5b.\n\n'+old)
print(json.dumps({k:v for k,v in result.items() if k not in ('fresh_worker_restore',)},indent=2));print(path)
