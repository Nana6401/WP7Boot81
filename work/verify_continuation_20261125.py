"""Read-only fresh restore audit for the1.5b continuation milestone."""
import sys,json,zipfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
from checkpoint_codec import load_checkpoint,architectural_state,sha_file
p=json.loads((ROOT/'outputs/checkpoints/latest.json').read_text());assert sha_file(p['path'])==p['sha256']
g=load_checkpoint(p['path']);u=g['u'];before=architectural_state(u);now=g['instruction_clock'].now()
assert g['kernel_instruction_estimate']>=1500000000
assert g['out']['stop_reason']=='Requested estimated instruction target reached'
assert not g.get('kernel_debug_events')
gcc=g['gcc_config_model'];m=g['mmcc_model'];pll8=gcc.pll_model.vote_backend;sd=g['sdcc_idle']
for model in (m.gfx3d_clock,m.mdp_clock,m.rot_core_clock):
 assert model.registers is m.registers and model.pll_bank is m.pll_model and model.pll8 is pll8
 assert model.clock.__self__ is g['instruction_clock']
assert m.pll_model.pll2_backend.bank is m.pll_model
assert m.pll_model.pll2_backend.clock.__self__ is g['instruction_clock']
assert m.mdp_lut_clock.parent is m.mdp_clock
for model in (gcc.sdc_hclk,gcc.sdc_apps):
 assert model.registers is gcc.values and model.clock.__self__ is g['instruction_clock']
assert gcc.sdc_apps.pll8 is pll8
assert gcc.sdcc_idle is sd and sd.gic is g['gic_model'] and sd.card.media is g['disk']
assert sd.clock.__self__ is g['instruction_clock'] and sd.card.clock.__self__ is g['instruction_clock']
assert len(sd.card.ext_csd)==512 and int.from_bytes(sd.card.ext_csd[212:216],'little')==g['disk'].size//512
assert sd.fifo.record['bytes_read']>=512 and sd.fifo.record['transfers_completed']>=1
with zipfile.ZipFile(p['path']) as z:manifest=json.loads(z.read('manifest.json'))
archive=Path(p['path']).with_suffix('.sources.zip')
with zipfile.ZipFile(archive) as z:
 for name,digest in manifest['dependencies'].items():assert hashlib.sha256(z.read(Path(name).relative_to(ROOT).as_posix())).hexdigest()==digest,name
kernel=sha_file(ROOT/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe')
assert kernel=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
assert before==architectural_state(u) and now==g['instruction_clock'].now()
result=dict(passed=True,checkpoint=p,pc=hex(before['registers']['PC']),stop=g['out']['stop_reason'],guest_instructions_during_verification=0,shared_clock_graph_and_device_aliases=True,source_archive=str(archive),archived_dependencies=len(manifest['dependencies']),unchanged_kernel_sha256=kernel,card_state=sd.card.state,card_identity='Explicit synthetic WPBOOT virtual MMC; not the phone CID',pio_bytes_read=sd.fifo.record['bytes_read'],pio_transfers_completed=sd.fifo.record['transfers_completed'],sdcc_irq136_acknowledgements=g['gic_model'].acknowledgements.count(136),commands=sd.command_events[-16:],scope='Offline simulation milestone; no full boot, physical driver port or flashable ROM inferred')
(ROOT/'outputs/verification/continuation-1500m-20261125.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
