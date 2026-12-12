from pathlib import Path
import sys,json,hashlib,shutil
root=Path(__file__).resolve().parents[1];report=root/'outputs/bootloader/analysis/efi-pool-store-diagnosis-20261117.json';d=json.loads(report.read_text());base=int(d['kernel_entry']['image_base'],16)
assert d['kernel_reached'] and not d['kernel_debug_events'] and not d['faults']
assert any(e['function']=='HalpTimerInitializeClock' and e['returned'] and e['result']=='0x0' for e in d['clock_initialization_events'])
pool=[e for e in d['translation_abort_delivery']['events'] if int(e['fault_pc'],16)-base==0x1bb448 and e['access']['write']]
assert {e['fault_address'] for e in pool}=={'0x85800000','0x85801000','0x85802000'}
verified=[]
for event in pool:
 before=next(x for x in d['native_exception_diagnostics'] if x.get('access',{}).get('address')==event['fault_address'] and x['access']['write'])
 retry=event['native_retry'];assert before['mapping']['kind']=='translation' and before['mapping']['second_descriptor']=='0x80'
 assert event['status']==0x807 and event['access']['instruction']=='c6f80080'
 assert retry['attempts']==1 and retry['completed'] and int(retry['next_pc'],16)==int(event['fault_pc'],16)+4
 assert retry['mapping']['kind']=='valid_translation' and retry['mapping']['physical_backed'] and retry['mapping']['ap']==1
 assert retry['value_hex']=='00000000'
 verified.append(dict(virtual_address=event['fault_address'],pte_before=before['mapping']['second_descriptor'],pte_after=retry['mapping']['second_descriptor'],physical_address=retry['mapping']['physical_address'],native_retry_completed=True,stored_value=retry['value_hex']))
source=root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe';digest=hashlib.sha256(source.read_bytes()).hexdigest();assert digest=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
guard=next(json.loads(p.read_text()) for p in (root/'outputs/verification').glob('continuation-2026-11-17-*.json') if json.loads(p.read_text()).get('report_name')==report.name)
result=dict(pool_blocker_fixed=True,boot_complete=False,scope='Offline emulator exception delivery, not a physical phone port',full_report=str(report),estimated_kernel_instructions=d['kernel_instruction_estimate'],pool_pages=verified,source_kernel_sha256=digest,next_stop=d['stop_reason'],next_stop_kernel_rva=hex(int(d['kernel_stop_state']['registers']['pc'],16)-base),next_stop_symbol='MiEnablePagingOfDriver+0x32',next_stop_limitation='Instruction page unreadable by old diagnostic reader; native exception number was not retained for this later stop',free_min_bytes=guard['free_min_bytes'],free_end_bytes=guard['free_end_bytes'],removed_duplicate_log_bytes=sum(x['bytes'] for x in guard['deleted']))
out=root/'outputs/verification/pool-store-blocker-verification-20261117.json';out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
