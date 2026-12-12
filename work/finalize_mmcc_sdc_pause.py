"""Freeze evidence and resume notes; does not command or execute the guest."""
import json,hashlib,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
name='efi-mmcc-sdc-paused-audited-20261119.json'
p=read('outputs/bootloader/analysis/'+name)
old=read('outputs/bootloader/analysis/efi-user-paused-after-thermal-rpm-mpm-20261119.json')
guard=read('outputs/verification/current-storage-guard.json');control=Path(guard['live_control_directory'])
status=json.loads((control/'status.json').read_text())
assert status['state']=='paused' and (control/'pause.request').exists()
assert status['estimated_kernel_instructions']==p['kernel_instruction_estimate']==1420088242
assert p['kernel_stop_state']['registers']['pc']=='0x85c5826c'
assert p['sdc1_hwcg_fix']['completed'] and p['sdc1_hwcg_fix']['value']=='0x40'
assert not p['kernel_debug_events']
assert p['gcc_alias_audit']['pages']==old['gcc_alias_audit']['pages']
kernel=ROOT/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe'
assert sha(kernel)=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
backups=['outputs/device-backup/lumia800-full-disk.img','outputs/firmware-backups/os-new.nb','outputs/firmware-backups/RM914_3058.50000.1425.0001_RETAIL_eu_euro2_218_01_452872_prd_signed.ffu']
assert [((ROOT/f).stat().st_size) for f in backups]==[15938355200,384663552,1674575872]
archive=ROOT/'outputs/bootloader/emulator/mmcc-sdc-paused-20261119';archive.mkdir(exist_ok=False)
sources=['live_instruction_target.py','qcom_mmcc_config.py','donor_gcc_bus.py','donor_gcc_config.py','qcom_lcc_config.py','live_kernel_runtime.py','test_target_mmcc.py','test_mmcc_native_init.py','test_gcc_config_alias.py','test_lcc_query.py','explore_mmcc_init.py','finalize_mmcc_sdc_pause.py']
hashes={}
for f in sources:
 src=ROOT/'work'/f;shutil.copy2(src,archive/f);hashes[f]=sha(src)
for f in ['clock-8960-mirror.c','clock-8x60-mirror.c']:
 src=ROOT/'work/register-reference'/f;shutil.copy2(src,archive/f);hashes[f]=sha(src)
(archive/'sha256.json').write_text(json.dumps(hashes,indent=2))
irq=p['timer_irq_delivery']['events']
proof=dict(scope='Offline virtual-platform initialization only, not a physical driver port, full OS boot or flashable ROM',user_instruction='Finish current fix, then pause; supersedes this run to 1.75 billion',start_estimate=old['kernel_instruction_estimate'],final_estimate=p['kernel_instruction_estimate'],instruction_delta=p['kernel_instruction_estimate']-old['kernel_instruction_estimate'],state=status,report=name,report_sha256=sha(ROOT/'outputs/bootloader/analysis'/name),source_kernel_sha256=sha(kernel),backups=[dict(path=f,bytes=(ROOT/f).stat().st_size) for f in backups],free_space_bytes=shutil.disk_usage(ROOT).free,gcc_backing_pages_unchanged=True,gcc_page_hashes=p['gcc_alias_audit']['pages'],mmcc_accesses=len(p['mmcc_model']['accesses']),gcc_config_accesses=p['gcc_config_model']['accesses'],lcc_reads=p['lcc_model']['reads'],sdc1_completion=p['sdc1_hwcg_fix'],irq_entries=len(irq),irq18=sum(e.get('irq')==18 for e in irq),irq51=sum(e.get('irq')==51 for e in irq),native_fault_events=len(p['translation_abort_delivery']['events']),historical_host_fault_records=len(p['faults']),guest_debug_events=p['kernel_debug_events'],target_guard=p['instruction_target'],source_archive=str(archive),tests_passed=['test_target_mmcc.py: five native target boundary/retention cases and MMCC strictness','test_mmcc_native_init.py: complete original initializer in direct and MMU modes; rejects status/unsupported writes','test_gcc_config_alias.py: original I/O accessors and SDC1 read/OR/store, aliases, backing invariance, output-enable rejection','test_lcc_query.py: native source query and strict status/PLL/write rejection'])
(ROOT/'outputs/verification/mmcc-sdc-paused-proof-20261119.json').write_text(json.dumps(proof,indent=2))
historical=ROOT/'outputs/verification/HISTORICAL-HANDOFF-before-MMCC-SDC-20261119.md'
shutil.copy2(ROOT/'outputs/verification/CURRENT-HANDOFF-20261119.md',historical)
report='''# MMCC, GCC alias and SDC1 continuation — paused

The user clarified: finish the current fix, then pause. This overrides the earlier request to continue this run to 1.75 billion. The retained worker is confirmed paused at **1,420,088,242 estimated kernel instructions**, PC **0x85c5826c**, immediately after the original SDC1 clock-gating read/modify/write sequence. No further guest code ran after that boundary. The previous estimate was 1,419,717,206; this continuation added 371,036 estimated instructions.

## Changes and evidence

- Added a host translation-block stopping guard for 1,750,000,000 estimated instructions. It is installed but that target was not reached. Existing block accounting is unchanged; a final block can cross the target slightly. Five native boundary tests checked stopping and retained registers/RAM.
- Mapped the previously unbacked MMCC peripheral page at PA 0x04000000 through strict callbacks. Original reset and clock-bank initialization completed: 121 accesses, including 62 native stores. The complete original initializer also passed direct and translated scratch tests.
- MMCC is a finite virtual configuration scenario with a synthetic zero initial state. Several offsets have unconfirmed physical identities. Configuration writes latch; unlisted registers, status/lock requests and unsupported bits stop. This is not a hardware-accurate clock controller or Lumia 800 driver.
- Verified GCC alias 0x83ad2000 maps to the same PA 0x00900000 as the earlier sensor alias. Extended only the exact signed donor I/O-accessor dispatch. All four physical backing pages remain byte-for-byte unchanged, including across the live run. Other ambiguous accesses remain guarded.
- Added finite GCC configuration latches at 0x2190 and SDC1 HCLK_CTL 0x2820. The latter supports only HWCG bit6 (0x40); output-enable bit4 is rejected. The original donor read/OR/store executed live and the one-shot host observer stopped before the next caller instruction.
- Added a declared disabled LCC audio NS/MD configuration scenario at PA 0x28000000. Seven native configuration reads completed. All writes, PLL/status and unknown reads remain unsupported. A native PCM source query passed in isolation. Initial zeros are synthetic configuration inputs, not measured phone state.
- No additional diagnostic IRQ kick, interrupt budget extension, guest kernel binary patch, PTE modification or phone flash was performed in this continuation. Earlier synthetic-platform accommodations and the previously documented diagnostic RPM recovery remain limitations.

## Retained state and continuation

- Worker PID 5700; session work/continuation-2026-11-17-7d8594fd. pause.request is present. Do not remove it or resume until explicitly authorized. Do not close/reboot: JSON reports do not serialize RAM.
- Final snapshot: outputs/bootloader/analysis/efi-mmcc-sdc-paused-audited-20261119.json. Frozen evidence: outputs/verification/mmcc-sdc-paused-proof-20261119.json. Source/reference archive: outputs/bootloader/emulator/mmcc-sdc-paused-20261119/sha256.json.
- Latest stop is the requested observation boundary, not a newly discovered error. On explicit resume, the next instruction is the original `movs r0,#1` at 0x85c5826c. Its function epilogue and subsequent initialization have not run. Further clock configuration or status requests may stop on unsupported devices.
- The 1.75 billion host guard remains installed. Review the next requested scope before changing it. Do not infer full boot from instruction counts.
- Source kernel SHA256 remains 50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a. Full-device image, RainbowMod OS image and donor FFU are preserved at their original sizes. C: free space is recorded in the proof; no cleanup was needed.

This remains offline Unicorn plus synthetic EFI/MMIO validation. It has not produced a full boot, physical Lumia 800 driver port or NSS-flashable os-new.nb.
'''
(ROOT/'outputs/verification/MMCC-SDC-CONTINUATION-20261119.md').write_text(report)
(ROOT/'outputs/verification/CURRENT-HANDOFF-20261119.md').write_text('''# Current handoff — explicitly paused after SDC1 fix

**Latest instruction: finish the current fix, then pause.** The earlier 1.75 billion run request was superseded. Worker PID **5700** is confirmed **paused**, CPU/RAM retained, at **1,420,088,242 estimated instructions**, PC **0x85c5826c**. The SDC1 HWCG store completed with value **0x40**. No next initialization error has been probed.

Read **MMCC-SDC-CONTINUATION-20261119.md** and **mmcc-sdc-paused-proof-20261119.json**. Final snapshot: `outputs/bootloader/analysis/efi-mmcc-sdc-paused-audited-20261119.json`. Source/reference archive: `outputs/bootloader/emulator/mmcc-sdc-paused-20261119/sha256.json`.

Do not remove pause.request, resume, close the worker or reboot until the user explicitly resumes. Authoritative control directory comes from `outputs/verification/current-storage-guard.json`. Session: `work/continuation-2026-11-17-7d8594fd`. Reports do not serialize RAM.

This continuation added strict finite MMCC configuration, a verified second GCC accessor alias preserving overlapping RAM, read-only disabled audio-clock configuration, and SDC1 HWCG bit6 latching. Several inputs/register identities remain synthetic/unverified. Unknown/status/unsupported accesses stop. No full boot, physical port or flashable ROM has been achieved.

On explicit resume the next original instruction is `movs r0,#1` at 0x85c5826c, followed by its native epilogue. The 1.75 billion host guard remains installed but was not reached. See the report for tests and limitations; see THERMAL-RPM-MPM-CONTINUATION-20261119.md for earlier synthetic sensor/RPM/MPM work and the one-time diagnostic IRQ recovery. Historical handoff is archived as HISTORICAL-HANDOFF-before-MMCC-SDC-20261119.md.
''')
print(json.dumps({k:proof[k] for k in ['final_estimate','instruction_delta','free_space_bytes','irq_entries','native_fault_events','historical_host_fault_records','gcc_backing_pages_unchanged']},indent=2))
