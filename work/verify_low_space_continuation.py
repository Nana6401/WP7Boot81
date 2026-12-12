import json,hashlib,sys,shutil,bisect
from pathlib import Path
root=Path(__file__).resolve().parents[1]
name=sys.argv[1] if len(sys.argv)>1 else 'efi-after-symbol-notifications-20261117.json'
p=root/'outputs/bootloader/analysis'/name;d=json.loads(p.read_text())
assert d['kernel_reached'] and d['firmware_exited']
assert not d['faults'] and not d['kernel_debug_events']
assert any(e['function']=='HalpTimerInitializeClock' and e['returned'] and e['result']=='0x0' for e in d['clock_initialization_events'])
assert d['donor_disk_backend']['materialized_disk_bytes']==0
aborts=d['translation_abort_delivery']['events'];assert aborts and aborts[0]['status']==7 and aborts[0]['fault_address']=='0xc0400000'
notifications=d['debug_notification_delivery']['events'];assert {e['service'] for e in notifications}=={3,4}
source=root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe';digest=hashlib.sha256(source.read_bytes()).hexdigest();assert digest=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
assert not (root/'work/python/lumia520.img').exists()
symbols=json.loads((root/'outputs/driver-port/cpu-experiments/ntos-public-symbols.json').read_text());symbols.sort(key=lambda s:s['rva']);rvas=[s['rva'] for s in symbols];rva=int(d['kernel_stop_state']['registers']['pc'],16)-int(d['kernel_entry']['image_base'],16);symbol=symbols[bisect.bisect_right(rvas,rva)-1]
guards=[json.loads(x.read_text()) for x in (root/'outputs/verification').glob('continuation-2026-11-17-*.json')];guard=next(g for g in guards if g['report_name']==name)
result=dict(milestone_checks_passed=True,boot_complete=False,unhandled_cpu_exception=d['stop_reason'].startswith('Unsupported native CPU exception'),report=str(p),stop_reason=d['stop_reason'],estimated_kernel_instructions=d['kernel_instruction_estimate'],native_clock_init_success=True,translation_abort_events=len(aborts),symbol_notifications=len(notifications),stop_symbol=symbol['name'],stop_symbol_offset=hex(rva-symbol['rva']),kernel_source_sha256=digest,free_min_bytes=min(guard['free_min_bytes'],guard['free_end_bytes']),free_max_bytes=max(guard['free_max_bytes'],guard['free_end_bytes']),free_end_bytes=guard['free_end_bytes'],deleted_duplicate_log_bytes=sum(x['bytes'] for x in guard['deleted']),scope='Offline synthetic single-CPU control; not a physical port, full OS boot or flashable ROM')
(root/'outputs/verification/low-space-continuation-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
