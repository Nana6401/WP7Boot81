"""Record the held RPM interface stop without resuming or changing the CPU."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
import pefile
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
root=Path.cwd();report=root/'outputs/bootloader/analysis/efi-wfi-continuation-long-20261119.json'
d=json.loads(report.read_text());fault=d['faults'][-1]
assert d['kernel_instruction_estimate']==1381859246 and fault['address']=='0x108400' and fault['pc']=='0x85c66e40'
path=root/'outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys';p=pefile.PE(str(path))
assert p.get_data(0x2ce40,4).hex()=='c2f80054'
imports=[dict(dll=x.dll.decode(),name=i.name.decode(),address=hex(i.address)) for x in p.DIRECTORY_ENTRY_IMPORT for i in x.imports if i.address==0x448114]
assert imports[0]['name']=='KeBugCheck'
code=[dict(pc=hex(i.address),bytes=i.bytes.hex(),mnemonic=i.mnemonic,operands=i.op_str) for i in Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(p.get_data(0x2ce3e,0x64),0x85c66e3e)]
kernel=root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe';kh=hashlib.sha256(kernel.read_bytes()).hexdigest()
assert kh=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
proof=dict(instructions=d['kernel_instruction_estimate'],stop=d['stop_reason'],fault=fault,registers=d['kernel_stop_state']['registers'],source_module_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),kernel_sha256=kh,original_instructions=code,version_mismatch_call=imports,interpretation=dict(module_base='0x85c3a000',fault_rva='0x2ce40',effective_virtual='0x83b44400',physical='0x00108400',shared_base='0x00108000',control_offset='0x400',software_version_written_next=[3,0,1],required_firmware_major=3,mismatch_bugcheck='0x1300',note='Future branch established by original code, not executed; no guest bugcheck currently recorded'),guest_debug_events=d['kernel_debug_events'],wfi_wakes=len(d['wfi_wait']['events']),irq_entries=len(d['timer_irq_delivery']['events']),native_fault_events=len(d['translation_abort_delivery']['events']),host_fault_records=len(d['faults']),free_c_bytes=__import__('shutil').disk_usage('C:/').free,report_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),scope='Unimplemented donor RPM shared-register interface, not a proven Lumia 800 hardware defect or completed port')
target=root/'outputs/verification/rpm-interface-boundary-20261119.json'
if target.exists():raise ValueError('Refusing proof overwrite')
target.write_text(json.dumps(proof,indent=2));print('Saved',target);print('IRQ entries',proof['irq_entries'],'native faults',proof['native_fault_events'],'host records',proof['host_fault_records'])
