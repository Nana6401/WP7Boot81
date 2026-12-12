"""Publish the verified fatal checkpoint honestly as an unreached 5B target."""
import sys,json,hashlib,zipfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'work'))
from control_files import read_json,atomic_json,atomic_text
folder=ROOT/'outputs/verification'
latest=read_json(ROOT/'outputs/checkpoints/latest.json');proof=read_json(folder/'checkpoint-worker-restore.json')
guard=read_json(folder/'current-storage-guard.json');control=Path(guard['live_control_directory']);state=read_json(control/'status.json')
assert state['state']=='paused' and (control/'pause.request').exists() and latest['count']==4975266224
assert state['last_checkpoint']['sha256']==latest['sha256']==proof['checkpoint']['sha256'] and proof['passed'] and proof['count']==latest['count']
report=read_json(ROOT/'outputs/bootloader/analysis'/state['last_report']);fatal=report['active_bugcheck_audit'];assert fatal['code']=='0x7e' and fatal['active']==3
def verify_pair(path,current=False):
 path=Path(path);digest=hashlib.sha256(path.read_bytes()).hexdigest()
 with zipfile.ZipFile(path) as z:m=json.loads(z.read('manifest.json'))
 archive=path.with_suffix('.sources.zip')
 with zipfile.ZipFile(archive) as z:
  for name,expected in m['dependencies'].items():
   assert hashlib.sha256(z.read(Path(name).relative_to(ROOT).as_posix())).hexdigest()==expected
   if current:assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==expected,name
 return dict(path=str(path),sha256=digest,count=m['count'],source_archive=str(archive),source_archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),source_dependencies_verified=len(m['dependencies']))
saved=verify_pair(latest['path'],True);assert saved['sha256']==latest['sha256']
before=verify_pair(ROOT/'outputs/checkpoints/checkpoint-004948872871-1797088552935207700.wpckpt');assert before['sha256']=='0f57a15a2262e7ae0d3c09c8ca4d8098583996835bc53bc11441c10ed8f9da04'
wcnss=read_json(folder/'wcnss-loaded-5000m-checkpoint.json');assert wcnss['checkpoint_sha256']==latest['sha256'] and wcnss['all_file_payloads_match']
inputs=read_json(folder/'5000m-input-preservation-20261212.json');assert inputs['passed']
notes=read_json(folder/'continuation-5000m-changes.json')
result=dict(target=5000000000,target_reached=False,count=latest['count'],paused=True,pc=state['pc'],fatal=fatal,checkpoint=saved,fresh_worker_restore=proof,pre_failure_checkpoint=before,pre_failure_source_pair_verified=True,pre_failure_fresh_restore_tested_this_turn=False,wcnss_payloads_match=True,last_report=state['last_report'],free_bytes=shutil.disk_usage(ROOT).free,changes=notes,scope='Offline virtual platform. Guest fatal crash confirmed; latest checkpoint is for inspection, not forward boot continuation.')
prefix='REBOOT-SAFE-BLOCKER-5000M-20261212';atomic_json(folder/(prefix+'.json'),result)
text=f'''# 5B target not reached: verified fatal checkpoint

Paused at **{latest['count']:,} estimated instructions**, PC `{state['pc']}`. The requested 5,000,000,000 target was not reached. A real guest crash requires a different plan before further boot execution.

## Confirmed failure

`KiBugCheckActive=3`; bugcheck **0x7E**, parameters `{', '.join(fatal['parameters'])}`. Read-only stack audit [durable-stage-4975266224.json](durable-stage-4975266224.json) shows `KeBugCheck2 -> IoWriteCrashDump -> crashdmp.sys -> dump_dumpsd.sys` after the NULL callback in `qcpmic8930.sys`. Instructions after the NULL fault at 4,948,953,243 are crash handling, not forward boot progress. The earlier absence of host debug events did not establish recovery: the old observer missed direct internal KeBugCheck2 calls. That monitoring gap is now guarded and tested.

The caller at qcpmic RVA `0x1ff4` loads a callback from table RVA `0x3bfe0`, indexed by PMIC number with stride `0xf4`, callback offset `0xc`, and calls it with BLX. PMIC index 0 selected NULL at `0x8578afec`; the second callback slot `0x8578b0e0` is also zero. No callback, fatal branch, PTE or guest result was replaced.

## Reboot-safe state

Latest fatal checkpoint: [{Path(saved['path']).name}]({Path(saved['path']).as_posix()}).

SHA-256: `{saved['sha256']}`

Matching sources: [{Path(saved['source_archive']).name}]({Path(saved['source_archive']).as_posix()}). Checkpoint hash and every current/archived dependency were verified. A separate fresh worker restored CPU/MMU/VFP, RAM, virtual clock and device fingerprints, started paused, executed no guest instructions and exited cleanly. The original worker is paused. The latest checkpoint preserves the fatal state for inspection; the active-bugcheck guard refuses to resume it through the dump path.

Earlier pre-failure pair: [{Path(before['path']).name}]({Path(before['path']).as_posix()}) with its matching `.sources.zip`. Its file/source hashes were verified; a fresh restore of that historical pair was not performed this turn. Historical checkpoints require their exact archived source baseline; do not bypass dependency checks or mix code versions.

## Changes and checks

'''+''.join('- '+n+'\n' for n in notes)+f'''
The saved WCNSS data matches all three file-backed normal ELF load segments, byte for byte: [read-only proof](wcnss-loaded-5000m-checkpoint.json). This verifies guest storage copying, not authentication, remote CPU execution or Wi-Fi operation. Original kernel hash and original backup lengths passed [preservation checks](5000m-input-preservation-20261212.json).

## Next work

Trace how qcpmic populates the PMIC dispatch table and which interface or bus initialization is missing. Build and validate that backend/interface, then replay from the saved pre-failure checkpoint with matching sources and the internal bugcheck observer installed early. Resume instruction counting from the replay's actual state; do not count dump execution as new boot progress.

Free space: {result['free_bytes']/1024**3:.2f} GiB. Storage protection remained active; the target-specific sampler was stopped after the fatal pause. Original Lumia disk, FFU backing and RainbowMod backups remain preserved. No phone writes or flashing were performed. Full boot and Lumia hardware compatibility remain unverified.
'''
atomic_text(folder/(prefix+'.md'),text)
atomic_text(folder/'CONTINUATION-5000M-20261212.md',f'# Major-error pause before 5B\n\nTarget not reached. Verified fatal-state checkpoint at {latest["count"]:,}; guest bugcheck0x7e from NULL qcpmic callback. See [{prefix}]({prefix}.md). Fresh-worker restore passed. Latest checkpoint is for inspection; its fatal state must not be resumed. Next progress needs PMIC table/interface investigation and replay from the archived pre-failure pair at4,948,872,871, with matching sources and internal KeBugCheck2 observation.\n')
handoff=folder/'CURRENT-HANDOFF-20261119.md';atomic_text(handoff,f'Latest: major-error pause at {latest["count"]:,}; 5B NOT reached. Guest bugcheck0x7e confirmed, fatal-state restore verified. See [{prefix}]({prefix}.md). Earlier active entries below are historical.\n\n'+handoff.read_text(encoding='utf-8'))
print(json.dumps(dict(target_reached=False,count=latest['count'],restore_verified=True,free_gib=result['free_bytes']/1024**3,report=str(folder/(prefix+'.md')))))
