from pathlib import Path
import json,hashlib,bisect,sys
root=Path(__file__).resolve().parents[1];report=root/'outputs/bootloader/analysis'/(sys.argv[1] if len(sys.argv)>1 else 'efi-70million-idle-hints-continuation-20261118.json');d=json.loads(report.read_text())
assert d['kernel_reached'] and d['firmware_exited']
assert d['stop_reason']=='Bounded kernel instruction probe completed',d['stop_reason']
assert len(d['kernel_chunk_progress'])==70 and d['kernel_instruction_estimate']>=70000000
assert not d['faults'] and not d['kernel_debug_events']
assert any(e['function']=='HalpTimerInitializeClock' and e['returned'] and e['result']=='0x0' for e in d['clock_initialization_events'])
assert d['donor_disk_backend']['read_only'] and d['donor_disk_backend']['materialized_disk_bytes']==0
faults=d['translation_abort_delivery']['events'];assert all(e['native_retry']['completed'] for e in faults)
prefetch=[e for e in faults if e['exception']==3]
assert prefetch and all(e['native_retry']['completed'] for e in prefetch)
assert all(e['status'] in (5,7) and not e['access']['write'] for e in prefetch)
memset=[e for e in faults if e['access']['instruction']=='a3e80210']
assert memset and all(e['native_retry']['completed'] and e['native_retry']['writeback_matches'] for e in memset)
assert all(e['native_retry']['value_hex']==e['access']['value'].to_bytes(8,'little').hex() for e in memset)
assert all(x.get('mapping',{}).get('kind')=='translation' for x in d['native_exception_diagnostics'])
base=int(d['kernel_entry']['image_base'],16);symbols=json.loads((root/'outputs/driver-port/cpu-experiments/ntos-public-symbols.json').read_text());symbols.sort(key=lambda x:x['rva']);rva=int(d['kernel_stop_state']['registers']['pc'],16)-base;i=bisect.bisect_right([x['rva'] for x in symbols],rva);symbol=symbols[i-1]
digest=hashlib.sha256((root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe').read_bytes()).hexdigest();assert digest=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
guards=[json.loads(p.read_text()) for p in (root/'outputs/verification').glob('continuation-2026-11-17-*.json')];g=next(x for x in guards if x['report_name']==report.name)
result=dict(instruction_milestone_passed=True,estimated_kernel_instructions=d['kernel_instruction_estimate'],completed_chunks=len(d['kernel_chunk_progress']),stop_reason=d['stop_reason'],full_boot_observed=False,physical_hardware_validated=False,source_kernel_sha256=digest,native_prefetch_faults=len(prefetch),prefetch_retries=[dict(kernel_rva=hex(int(e['fault_pc'],16)-base),virtual_address=e['fault_address'],pte_before=e.get('second_descriptor',e.get('first_descriptor')),pte_after=e['native_retry']['mapping'].get('second_descriptor'),physical_address=e['native_retry']['mapping'].get('physical_address'),completed=e['native_retry']['completed']) for e in prefetch],native_memset_store_retries=len(memset),total_native_faults_delivered=len(faults),all_guest_retries_completed=True,data_translation_faults=sum(e['exception']==4 for e in faults),kernel_yield_sites=d['yield_hint_emulation'].get('kernel_executed_rvas',{}),timer_irq_entries=len(d['timer_irq_delivery']['events']),last_symbol=symbol['name'],last_symbol_offset=hex(rva-symbol['rva']),free_min_bytes=g['free_min_bytes'],free_end_bytes=g['free_end_bytes'],deleted_duplicate_log_bytes=sum(x['bytes'] for x in g['deleted']),full_report=str(report),scope='Single-vCPU synthetic firmware/MMIO control with explicit CPU experiments; estimated instructions are not complete-boot evidence')
(root/'outputs/verification/70million-milestone-20261118.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
