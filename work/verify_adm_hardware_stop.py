"""Freeze read-only evidence for the first unmodeled ADM DMA MMIO access."""
import sys,json,hashlib,subprocess
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
import pefile
root=Path(__file__).resolve().parents[1]
guard=json.loads((root/'outputs/verification/current-storage-guard.json').read_text());control=Path(guard['live_control_directory'])
status=json.loads((control/'status.json').read_text());assert status['state']=='idle' and status['estimated_kernel_instructions']==736616535
report=root/'outputs/bootloader/analysis'/status['last_report'];d=json.loads(report.read_text());fault=d['faults'][-1];regs=d['kernel_stop_state']['registers']
modules=json.loads((root/'outputs/verification/loaded-modules-709010479.json').read_text())['modules']
def module_for(address):
 return next((dict(name=m['name'],base=m['base'],rva=hex(address-int(m['base'],16))) for m in modules if int(m['base'],16)<=address<int(m['base'],16)+m['size']),None)
pc=int(regs['pc'],16);module=module_for(pc);assert module['name'].lower()=='qchalextqcadm3dma.dll' and module['rva']=='0x105a'
driver=root/'outputs/extracted/lumia520-mainos/Windows/System32/QCHalExtQcAdm3Dma.dll';pe=pefile.PE(str(driver))
assert pe.get_data(0x105a,4).hex()==fault['instruction_bytes']=='cf500431'
virtual=int(regs['r1'],16)+int(regs['r3'],16)
raw=subprocess.run([sys.executable,str(root/'work/live_probe_command.py'),'inspect','--address',hex(virtual),'--size','4','--write','--wait','5'],cwd=root,capture_output=True,text=True,check=True)
walk=json.loads(raw.stdout)['result'];assert walk['kind']=='physical_unbacked' and walk['physical_address']==fault['address']=='0x18320b00'
kernel=root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe';kh=hashlib.sha256(kernel.read_bytes()).hexdigest();assert kh=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
stack=json.loads((root/'outputs/verification/live-stage-736616535.json').read_text())
resolved=[dict(return_address=f['return_address'],module=module_for(int(f['return_address'],16)&~1),nearest_kernel_symbol=f['nearest_public']) for f in stack['frames']]
proof=dict(instructions=d['kernel_instruction_estimate'],stop_reason=d['stop_reason'],fault=fault,module=module,virtual_address=hex(virtual),physical_address=walk['physical_address'],write_value=int(regs['r7'],16),width=4,translation_walk=walk,register_layout_match=dict(base='0x18300000',domain_offset='0x20800',configuration_offset='0x300',channel=0,source='work/lk_umia/platform/msm_shared/dmov.h MDM9X15 layout; matching register pattern, not a chip identity assertion'),older_platform_candidate=dict(base='0xac400000',domain_offset='0x800',configuration_offset='0x300',channel0_address='0xac400b00',source='MSM7X30 conditional in local LK reference; NOT validated against Lumia 800 hardware/dump'),resolved_frames=resolved,delivered_native_faults=len(d['translation_abort_delivery']['events']),guest_debug_events=d['kernel_debug_events'],kernel_sha256=kh,driver_sha256=hashlib.sha256(driver.read_bytes()).hexdigest(),source_report=str(report),source_report_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),scope='Offline unmodeled peripheral stop; no MMIO backing, DMA completion or physical port fabricated')
assert json.loads((control/'status.json').read_text())==status
target=root/'outputs/verification/adm-hardware-blocker-20261119.json';assert not target.exists();target.write_text(json.dumps(proof,indent=2));print('Saved',target)
print(module,'VA',hex(virtual),'PA',fault['address'],'value',proof['write_value'])
for f in resolved:print(f['return_address'],f['module'])
