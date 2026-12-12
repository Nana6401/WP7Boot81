"""Verify the previously pending CmpAddSecurityCellToCache store in real probe evidence."""
from pathlib import Path
import argparse,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('report');parser.add_argument('--output',required=True);args=parser.parse_args()
for name in [args.report,args.output]:
 if Path(name).name!=name or '/' in name or chr(92) in name or ':' in name or not name.endswith('.json'):raise SystemExit('Expected a plain JSON basename')
source=ROOT/'outputs/bootloader/analysis'/args.report;d=json.loads(source.read_text());base=int(d['kernel_entry']['image_base'],16)
hits=[e for e in d['translation_abort_delivery']['events'] if e['access']['instruction']=='43f83570' and int(e['fault_pc'],16)-base==0x2f971e]
assert hits,'No native fault/retry at the previously pending store was observed'
proof=[]
for e in hits:
 access=e['access'];retry=e['native_retry'];assert access['write'] and access['size']==4 and not access.get('writeback',False)
 assert retry['completed'] and retry['attempts']>=1 and int(retry['next_pc'],16)==int(e['fault_pc'],16)+4
 assert retry['mapping']['kind']=='valid_translation' and retry['mapping']['physical_backed']
 assert retry['value_hex']==access['value'].to_bytes(4,'little').hex()
 proof.append(dict(kernel_rva='0x2f971e',instruction=access['instruction'],virtual_address=e['fault_address'],stored_value_hex=retry['value_hex'],pte_before=e.get('second_descriptor'),pte_after=retry['mapping'].get('second_descriptor'),physical_address=retry['mapping'].get('physical_address'),native_retry_completed=True))
kernel=ROOT/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe';digest=hashlib.sha256(kernel.read_bytes()).hexdigest();assert digest=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
result=dict(previous_register_store_blocker_verified_fixed=True,estimated_kernel_instructions=d['kernel_instruction_estimate'],source_report=str(source),proof=proof,subsequent_stop=d['stop_reason'],subsequent_guest_debug_events=len(d['kernel_debug_events']),subsequent_host_memory_faults=len(d['faults']),source_kernel_sha256=digest,scope='Offline native retry evidence only; no physical phone or complete OS boot claim')
output=ROOT/'outputs/verification'/args.output
if output.exists():raise SystemExit('Refusing to overwrite an earlier proof')
output.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
