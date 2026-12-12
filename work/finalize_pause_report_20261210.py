"""Verify and document the genuine pre-target SMD stop."""
import json,hashlib,zipfile,shutil
from pathlib import Path
from control_files import read_json,atomic_json,atomic_text
root=Path.cwd();folder=root/'outputs/verification';latest=read_json(root/'outputs/checkpoints/latest.json');guard=read_json(folder/'current-storage-guard.json');control=Path(guard['live_control_directory']);state=read_json(control/'status.json');proof=read_json(folder/'checkpoint-worker-restore.json');terminal=read_json(folder/'terminal-checkpoint-restore-20261210.json')
assert state['state']=='paused' and (control/'pause.request').exists()
assert latest['count']==state['estimated_kernel_instructions']==3742328018<3750000000
assert proof['passed'] and terminal['passed'] and proof['checkpoint']['sha256']==terminal['checkpoint']['sha256']==latest['sha256']
checkpoint=Path(latest['path']);sources=checkpoint.with_suffix('.sources.zip');assert hashlib.sha256(checkpoint.read_bytes()).hexdigest()==latest['sha256']
with zipfile.ZipFile(checkpoint) as z:manifest=json.loads(z.read('manifest.json'))
with zipfile.ZipFile(sources) as z:
 for name,digest in manifest['dependencies'].items():
  assert hashlib.sha256(z.read(Path(name).relative_to(root).as_posix())).hexdigest()==digest
  assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest
archive=read_json(folder/'rar-report-archive-20261210.json');assert archive['verified'] and archive['cleanup_completed']
notes=read_json(folder/'continuation-3750m-changes.json')
result=dict(count=latest['count'],target=3750000000,target_reached=False,paused=True,pc=state['pc'],stop=state['last_stop'],checkpoint=latest,source_archive=str(sources),source_sha256=hashlib.sha256(sources.read_bytes()).hexdigest(),fresh_worker_restore=proof,terminal_restore=terminal,changes=notes,archive_receipt='rar-report-archive-20261210.json',free_bytes=shutil.disk_usage(root).free,blocker=dict(driver='qcsmd8930.sys',bugcheck='0x121',parameter1='0x20000',caller_rva='0x599a',message='smd_init: SMD protocol version (%d) does not match',query=dict(item='0x6b',version='0x20000',mask='0xffffffff',callback='qcsmem8930.sys+0x24a8',allocation_size=128),scope='Cold virtual SMEM profile has no initialized heap or firmware peer. Driver queries protocol version and receives failure; root-cause replay remains required.'),replay_checkpoint=str(root/'outputs/checkpoints/checkpoint-003724337116-1796907096069540900.wpckpt'),scope='Offline Unicorn emulation; full boot and physical Lumia compatibility unverified')
prefix='REBOOT-SAFE-PAUSE-3742M-20261210';atomic_json(folder/(prefix+'.json'),result)
text=f"""# Reboot-safe pause at {latest['count']:,} estimated instructions

Target3,750,000,000 was **not reached**. Paused at a real guest KeBugCheckEx, PC{state['pc']}. No phone was flashed.

## Storage cleanup

41 closed reports were compressed into RAR:1,329,155,413 original bytes to21,999,792 bytes, reclaiming1,307,155,621 bytes. RAR CRC and extracted SHA256 checks passed before the listed originals were removed. Receipt: [rar-report-archive-20261210.json](rar-report-archive-20261210.json). Original Lumia disk dump, FFU backing, RainbowMod image and active/root-cause reports remain preserved. Free space now{result['free_bytes']/1024**3:.2f}GiB.

## Changes

"""+''.join('- '+n+'\n' for n in notes)+f"""
## Actual blocker

qcsmd8930.sys raises0x121 with parameter1=0x20000. Its RVA0x5884 zero-result branch leads toRVA0x599a and the literal `smd_init: SMD protocol version (%d) does not match`, then fatal wrapperRVA0x9820 calls KeBugCheckEx.

The native initializer requests item0x6b, version0x20000, mask0xffffffff. The live query pointer0x817174a9 resolves to qcsmem8930.sys RVA0x24a8. That function requests a128-byte shared allocation viaRVA0x2130, returns0 if unavailable, otherwise publishes the local version at offset0x20 and checks32 version words. The existing ColdSmem profile explicitly supplies an uninitialized heap and no peer. This is a shared-memory firmware-model boundary, not another clock register. The public generic0x121 documentation does not define this donor-specific parameter; the diagnosis comes from the donor code.

Read-only module/frame audit: [durable-stage-3742328018.json](durable-stage-3742328018.json),126 loaded modules and no audit errors. PnP/WDF reached qcsmd AddDevice; list membership does not establish successful driver startup. Original failure report: outputs/bootloader/analysis/{state['last_report']}.

## Checkpoint validation

Checkpoint: [{checkpoint.name}]({checkpoint.as_posix()})

SHA256 `{latest['sha256']}`

Matching archive: [{sources.name}]({sources.as_posix()}). Every archived dependency and current source hash matched. A fresh worker restored CPU/MMU/VFP, RAM, clock and device fingerprints, started paused and executed no guest instructions. A separate terminal-state test preserved the debug event and verified resume refusal with CPU/clock/count/devices unchanged.

Restoration previously failed because native-observer installation rejected retained debug events. The checkpoint loader now explicitly permits bookkeeping reattachment for a stopped checkpoint. Ordinary installation still rejects stopped guests; live_kernel_runtime.resume_kernel still rejects every retained bugcheck. No fatal event or guest result was cleared.

## Next work and resume

Keep this failing checkpoint as evidence. There is also a pre-SMD checkpoint at3,724,337,116 with its matching source archive. Do not resume from the fatal call.

Trace qcsmem allocationRVA0x2130 and the earlier initialized-heap observations. Define a coherent bounded SMEM heap/version ownership model, with real allocation bounds, zero/unallocated semantics and explicit peer state. Replay from before affected observations (possibly earlier than3.724b). Test allocation failure and version mismatch as negative controls; do not hardcode query success or skip the fatal branch. Use matching archived source dependencies when restoring an older checkpoint. The remaining target is3.75b; it has not been achieved.

After reboot, work/restore_latest_checkpoint.py with the bundled Python restores the latest failure state paused. It refuses to duplicate a live worker. This stop requires a model/replay plan before executing again.

This remains offline emulation. No full boot, physical Lumia driver port or flashable ROM is established.
"""
atomic_text(folder/(prefix+'.md'),text)
handoff=folder/'CURRENT-HANDOFF-20261119.md';old=handoff.read_text(encoding='utf-8');atomic_text(handoff,f'Latest verified pause:3,742,328,018; target3.75b NOT reached. Real SMD protocol bugcheck preserved; fresh-worker and terminal-state restore tests passed. See [{prefix}]({prefix}.md). Older entries below are historical.\n\n'+old)
print(json.dumps(dict(report=str(folder/(prefix+'.md')),count=latest['count'],target_reached=False,checkpoint_sha256=latest['sha256'],source_files_verified=len(manifest['dependencies']),free_bytes=result['free_bytes']),indent=2))
