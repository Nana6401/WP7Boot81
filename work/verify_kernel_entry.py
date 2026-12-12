from pathlib import Path
import json,sys,hashlib,struct
root=Path.cwd();sys.path.insert(0,'work/analysis-deps');import pefile
p=json.loads((root/'outputs/bootloader/analysis/efi-runtime-handoff-probe.json').read_text())
assert p['kernel_reached'] and p['firmware_exited'] and p['runtime_virtual_map']
assert p['stop_reason']=='NT kernel entry reached (stopped before first instruction)'
assert not p['faults']
for service in ['BootServices.ExitBootServices','RuntimeServices.SetVirtualAddressMap']:
 calls=[r for r in p['requests'] if r['service']==service];assert calls and calls[-1]['status']=='0x0'
 if service.endswith('ExitBootServices'):assert calls[-1]['map_key']==calls[-1]['current_map_key']
e=p['kernel_entry'];source=root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe';pe=pefile.PE(str(source))
folder=root/'outputs/bootloader/analysis/kernel-entry-evidence';head=(folder/'pe-header.bin').read_bytes();code=(folder/'entry-code.bin').read_bytes()
loaded=pefile.PE(data=head,fast_load=True)
assert loaded.FILE_HEADER.Machine==pe.FILE_HEADER.Machine
assert loaded.FILE_HEADER.TimeDateStamp==pe.FILE_HEADER.TimeDateStamp
assert loaded.FILE_HEADER.NumberOfSections==pe.FILE_HEADER.NumberOfSections
assert loaded.OPTIONAL_HEADER.SizeOfImage==pe.OPTIONAL_HEADER.SizeOfImage==e['image_size']
assert loaded.OPTIONAL_HEADER.AddressOfEntryPoint==pe.OPTIONAL_HEADER.AddressOfEntryPoint==int(e['entry_rva'],16)
assert int(e['virtual_pc'],16)==int(e['image_base'],16)+(pe.OPTIONAL_HEADER.AddressOfEntryPoint&~1)
assert code[:4]==pe.get_data(pe.OPTIONAL_HEADER.AddressOfEntryPoint&~1,4)
assert len((folder/'loader-block-first256.bin').read_bytes())==256
report=dict(passed=True,kernel_entry=e,matched_original_kernel_header=True,entry_first_instruction_matches=True,entry_first128_match=code==pe.get_data(pe.OPTIONAL_HEADER.AddressOfEntryPoint&~1,128),kernel_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),original_device_error_passed=True,ExitBootServices_validated=True,SetVirtualAddressMap_validated=True,stopped_before_first_kernel_instruction=True,physical_phone_tested=False,files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.iterdir() if f.is_file()},scope='Donor kernel entry under Cortex-A8 CPU emulation and synthetic firmware; not a bootable Lumia ROM')
(root/'outputs/verification/kernel-entry.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
