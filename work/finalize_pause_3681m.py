import sys,json,hashlib,zipfile,shutil
from pathlib import Path
sys.path.insert(0,'work')
from control_files import read_json,atomic_json,atomic_text
root=Path.cwd();folder=root/'outputs/verification';latest=read_json(root/'outputs/checkpoints/latest.json');proof=read_json(folder/'checkpoint-worker-restore.json');guard=read_json(folder/'current-storage-guard.json');control=Path(guard['live_control_directory']);state=read_json(control/'status.json')
assert state['state']=='paused' and (control/'pause.request').exists() and latest['count']==state['estimated_kernel_instructions']==proof['count']==3680978870
assert proof['passed'] and proof['checkpoint']['sha256']==latest['sha256']
p=Path(latest['path']);source=p.with_suffix('.sources.zip');assert hashlib.sha256(p.read_bytes()).hexdigest()==latest['sha256']
with zipfile.ZipFile(p) as z:manifest=json.loads(z.read('manifest.json'))
with zipfile.ZipFile(source) as z:
 for name,digest in manifest['dependencies'].items():
  rel=Path(name).relative_to(root).as_posix();assert hashlib.sha256(z.read(rel)).hexdigest()==digest;assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest
notes=read_json(folder/'continuation-3750m-changes.json')
notes.append('Added GSBI1..12 QUP fractional clocks with1us virtual gate delay, existing PXO/PLL8 availability and shared halt-bit merging. Constrained zero/all-one complement padding is ignored outside the effective8-bit M/N fields; other padding is rejected.24MHz, timing, PLL-loss, active-reprogram and shared-status tests pass.')
notes.append('Added IJPEG AHB/core clocks, documented AXI/AHB/core reset latches and a timed JPEG GFS power switch. Tests verify27MHz PXO and153.6MHz fractional rates, gate/reset timing, PLL/rail loss and independent halt/power bits. Reserved NS padding uses an explicitly virtual constrained write-ignore convention. No JPEG engine, DMA completion or physical-hardware validation is provided.')
atomic_json(folder/'continuation-3750m-changes.json',notes)
blocker=dict(stop=state['last_stop'],pc=state['pc'],physical_register='0x04000104',pending_value='0x00ff0004',register='MMCC VFE_CC',next_action='Implement and validate VFE camera root/branch clock before replaying the pending store. The attempted PowerShell edit failed parsing, so no VFE model was installed.',vfe_model_file_exists=(root/'work/mmcc_vfe_clock.py').exists())
assert not blocker['vfe_model_file_exists']
result=dict(paused=True,count=latest['count'],target=3750000000,target_reached=False,checkpoint=latest,source_archive=str(source),source_archive_bytes=source.stat().st_size,source_archive_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),fresh_worker_restore=proof,blocker=blocker,changes=notes,control_directory=str(control),worker_pid=guard['child_pid'],last_report=state['last_report'],free_bytes=shutil.disk_usage(root).free,scope='Offline Unicorn simulation; full boot and Lumia hardware compatibility unverified')
prefix='REBOOT-SAFE-PAUSE-3681M-20261208';atomic_json(folder/(prefix+'.json'),result)
text=f'''# Reboot-safe pause at {latest['count']:,} estimated instructions

The worker is paused at {state['pc']}. Target3,750,000,000 remains pending; no guest execution will continue automatically.

Checkpoint: [{p.name}]({p.as_posix()})

SHA-256: `{latest['sha256']}`

Matching sources: [{source.name}]({source.as_posix()}). The checkpoint hash, every archived dependency and every current dependency were verified. A separate fresh worker restored CPU/MMU/VFP, RAM, virtual time and device fingerprints, started paused, executed no guest instructions and exited cleanly. The original worker remains paused.

## Next blocker

{state['last_stop']}. The pending store is0x00ff0004 to physical0x04000104 (VFE_CC). No VFE clock backend was installed: the attempted edit failed PowerShell parsing before execution. Implement the documented VFE root/branch/MND clock and shared halt bit before resuming the store. Keep the existing3.75-billion native cap; the counter must not be changed manually.

## Work preserved

'''+''.join('- '+n+'\n' for n in notes)+f'''
## Recovery

Use the bundled Python with work/live_probe_command.py status first. After reboot, work/restore_latest_checkpoint.py restores outputs/checkpoints/latest.json into a paused, storage-monitored worker. Do not start a duplicate executing CPU. The matching source archive is preserved if dependencies later change; the loader deliberately rejects mismatched files.

The earlier SLIMbus bugcheck state is preserved separately in slimbus-bugcheck-checkpoint-20261208.json. See slimbus-four-ee-root-cause-20261208.json for the observed policy-count mismatch and successful native allocation after replay. That bugcheck was not suppressed.

Free space at verification: {result['free_bytes']/1024**3:.2f} GiB. Storage monitoring remains active. Original phone dump, FFU backing, RainbowMod backup and matching checkpoint sources remain preserved. No new report compression was performed after the last failed VFE command.

Latest emulator report: {state['last_report']}. Machine-readable handoff: {prefix}.json. Restore proof: checkpoint-worker-restore.json.

This is offline simulation progress, not proof of full boot, a physical driver/bootloader port or a flashable ROM.
'''
atomic_text(folder/(prefix+'.md'),text)
handoff=folder/'CURRENT-HANDOFF-20261119.md';old=handoff.read_text(encoding='utf-8');atomic_text(handoff,f'Latest verified PAUSE: {latest["count"]:,} estimated instructions (8 December2026). Target3.75b remains pending. See [{prefix}]({prefix}.md). Fresh-worker restore passed. Next blocker: VFE_CC write0x00ff0004 at physical0x04000104; no VFE backend installed. Older active/pause entries below are historical.\n\n'+old)
print(json.dumps(dict(count=result['count'],paused=True,checkpoint=latest['path'],hash_verified=True,sources_verified=True,fresh_restore_passed=True,target_reached=False,report=str(folder/(prefix+'.md')),free_bytes=result['free_bytes']),indent=2))
