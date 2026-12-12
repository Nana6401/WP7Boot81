from pathlib import Path
import sys,json,hashlib,struct
root=Path.cwd();sys.path.insert(0,'work/analysis-deps');import pefile
p=json.loads((root/'outputs/bootloader/analysis/efi-donor-disk-probe.json').read_text())
f=root/'outputs/extracted/lumia520-mainos/Windows/System32/Boot/winload.efi';pe=pefile.PE(str(f))
assert len(p['mapped_pe_images'])==1
image=p['mapped_pe_images'][0];fault=p['faults'][0];base=int(image['base'],16);rva=int(fault['pc'],16)-base
assert pe.OPTIONAL_HEADER.SizeOfImage==image['image_size']
assert pe.OPTIONAL_HEADER.AddressOfEntryPoint==int(image['entry_rva'],16)
assert pe.get_data(rva,4).hex()==fault['instruction_bytes']
assert fault['address']=='0xc0300c00'
assert int(fault['cp15']['sctlr'],16)&1==0
assert not any(r['service']=='RuntimeServices.ResetSystem' for r in p['requests'])
assert any(r['service']=='BlockIO.ReadBlocks' and r.get('backing_byte_offset')==234881024 for r in p['requests'])
report=dict(passed=True,scope='Verified offline progress to donor winload, not a successful OS boot',winload_source=str(f.relative_to(root)),winload_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),image_metadata_match=True,fault_instruction_matches_winload=True,winload_rva=hex(rva),reset_not_requested_in_this_run=True,mainos_partition_reads_observed=True,fault=fault,kernel_reached=False,major_blocker='Probe enters UEFI with MMU disabled, violating ARM UEFI entry requirements; translation setup must be corrected before interpreting winload paging accesses.')
(root/'outputs/verification/winload-entry.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
