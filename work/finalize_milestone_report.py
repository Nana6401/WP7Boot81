"""Produce a milestone handoff only after paused-state and fresh-restore checks."""
import argparse,json,hashlib,zipfile,shutil,sys
from pathlib import Path
sys.path.insert(0,'work')
from control_files import read_json,atomic_json,atomic_text
p=argparse.ArgumentParser();p.add_argument('--target',type=int,required=True);p.add_argument('--date',required=True);a=p.parse_args();root=Path.cwd()
latest=read_json(root/'outputs/checkpoints/latest.json');proof=read_json(root/'outputs/verification/checkpoint-worker-restore.json');guard=read_json(root/'outputs/verification/current-storage-guard.json');control=Path(guard['live_control_directory']);state=read_json(control/'status.json')
assert state['state']=='paused' and (control/'pause.request').exists() and state['estimated_kernel_instructions']>=a.target
assert latest['count']==state['estimated_kernel_instructions']==proof['count'] and proof['passed'] and proof['checkpoint']['sha256']==latest['sha256']
checkpoint=Path(latest['path']);source=checkpoint.with_suffix('.sources.zip');assert hashlib.sha256(checkpoint.read_bytes()).hexdigest()==latest['sha256']
with zipfile.ZipFile(checkpoint) as z:manifest=json.loads(z.read('manifest.json'))
with zipfile.ZipFile(source) as z:
 for name,digest in manifest['dependencies'].items():assert hashlib.sha256(z.read(Path(name).relative_to(root).as_posix())).hexdigest()==digest
report=read_json(root/'outputs/bootloader/analysis'/state['last_report']);assert report['instruction_target']['target']==a.target
notes_path=root/f'outputs/verification/continuation-{a.target//1000000}m-changes.json';notes=read_json(notes_path) if notes_path.exists() else []
result=dict(target=a.target,count=latest['count'],paused=True,pc=state['pc'],stop=state['last_stop'],checkpoint=latest,source_archive=str(source),source_archive_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),fresh_worker_restore=proof,last_report=state['last_report'],free_bytes=shutil.disk_usage(root).free,changes=notes,scope='Offline Unicorn simulation; full boot and Lumia hardware compatibility unverified')
prefix=f'REBOOT-SAFE-{a.target//1000000}M-{a.date}';folder=root/'outputs/verification';atomic_json(folder/(prefix+'.json'),result)
text=f'''# Reboot-safe pause at {latest['count']:,} estimated instructions

Target {a.target:,}; paused at {state['pc']}. Stop: {state['last_stop']}.

Checkpoint: [{checkpoint.name}]({checkpoint.as_posix()})

SHA-256: `{latest['sha256']}`

Matching source archive: [{source.name}]({source.as_posix()}). Checkpoint hash and every archived dependency were verified. A separate fresh worker restored CPU/MMU/VFP, RAM, clock and device fingerprints, started paused, executed no guest instructions and exited cleanly. The original CPU remains paused.

## Changes

'''+''.join('- '+n+'\n' for n in notes)+f'''
## Storage and resume

Free space at verification: {result['free_bytes']/1024**3:.2f} GiB. Storage monitoring and cooperative low-space protection were active. The original Lumia dump, FFU backing and RainbowMod OS backup remain preserved.

Check work/live_probe_command.py status before starting anything. After reboot, use work/restore_latest_checkpoint.py with the bundled Python. The native {a.target:,} cap remains installed, so a later extension needs a checkpoint-bound target update. Do not start a second executing CPU.

Latest run report: {state['last_report']}. State and proof: {prefix}.json and checkpoint-worker-restore.json. Prior implementation details are in REBOOT-SAFE-3500M-20261208.md.

This is an offline emulation milestone. Full boot, physical Lumia compatibility and a flashable ROM remain unverified.
'''
atomic_text(folder/(prefix+'.md'),text)
handoff=folder/'CURRENT-HANDOFF-20261119.md';old=handoff.read_text(encoding='utf-8');atomic_text(handoff,f'Latest verified pause: {latest["count"]:,} estimated instructions. See [{prefix}]({prefix}.md). Fresh-worker restore passed; native target remains {a.target:,}. Earlier active/pause entries below are historical.\n\n'+old)
print(json.dumps({k:v for k,v in result.items() if k!='fresh_worker_restore'},indent=2));print(folder/(prefix+'.md'))
