from pathlib import Path
import json
root=Path.cwd();analysis=root/'outputs/bootloader/analysis'
control=json.loads((analysis/'efi-mmu-probe.json').read_text())
fixed=json.loads((analysis/'efi-mmu-uc-probe.json').read_text())
def checkpoint(probe,rva):return next(x for x in probe['winload_checkpoints'] if x['rva']==rva)
assert checkpoint(fixed,'0x10094')['r1']=='0x288132'
assert int(checkpoint(fixed,'0x10094')['sctlr'],16)&1
assert checkpoint(control,'0x431ce')['r0']=='0xc0000017'
assert checkpoint(fixed,'0x431ce')['r0']=='0x0'
assert checkpoint(fixed,'0x2e7a6')['r0']=='0x0'
assert fixed['stop_reason']=='Donor winload returned 0xc000000e'
assert not fixed['faults']
setup=fixed['firmware_mmu'];assert setup['storage_bytes']==0x84000
report=dict(passed=True,scope='Offline paging and initialization progress only',firmware_mmu=setup,old_fault_passed=checkpoint(fixed,'0x10094'),WB_only_heap_result=checkpoint(control,'0x431ce')['r0'],UC_WB_heap_result=checkpoint(fixed,'0x431ce')['r0'],winload_memory_initialization_result=checkpoint(fixed,'0x2e7a6')['r0'],new_boundary=fixed['stop_reason'],invalid_memory_faults=fixed['faults'],kernel_reached=False,limitation='STATUS_NO_SUCH_DEVICE cause not identified; no physical hardware validation or flashable port.')
(root/'outputs/verification/mmu-progress.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
