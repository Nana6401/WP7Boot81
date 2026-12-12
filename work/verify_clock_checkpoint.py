"""Verify newly added clock graph identities in an independently restored save."""
import sys,json,hashlib,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
from checkpoint_codec import load_checkpoint,architectural_state
p=json.loads((ROOT/'outputs/checkpoints/latest.json').read_text());g=load_checkpoint(p['path']);before=architectural_state(g['u']);m=g['mmcc_model'];b=g['gcc_config_model'].pll_model
assert m.mdp_lut_clock.parent is m.mdp_clock
assert m.mdp_clock.registers is m.registers and m.vsync_clock.registers is m.registers
assert b.vote_backend.bank is b and b.record['pll8_votes'] is b.vote_backend.record
assert m.power_model.mdp is m.display_power and m.display_power.registers is m.registers
for model in (m.dsi_pxo_clock,m.dsi_byte_clock,m.dsi_escape_clock,m.dsi_pixel_clock):assert model.registers is m.registers
for model in (m.mdp_clock,m.mdp_ahb_clock,m.mdp_axi_clock,m.mdp_lut_clock,m.vsync_clock,b.vote_backend,m.dsi_pxo_clock,m.dsi_byte_clock,m.dsi_escape_clock,m.dsi_pixel_clock,m.display_power,*m.dsi_ahb_clocks.values()):assert model.clock.__self__ is g['instruction_clock']
assert b.vote_backend.votes==0x100 and b.vote_backend.running
with zipfile.ZipFile(p['path']) as z:manifest=json.loads(z.read('manifest.json'))
with zipfile.ZipFile(Path(p['path']).with_suffix('.sources.zip')) as z:
 for name,digest in manifest['dependencies'].items():assert hashlib.sha256(z.read(Path(name).relative_to(ROOT).as_posix())).hexdigest()==digest
assert before==architectural_state(g['u'])
report=dict(passed=True,checkpoint=p,clock_graph_aliases_preserved=True,all_clocks_share_restored_virtual_time=True,archived_dependencies_verified=len(manifest['dependencies']),guest_instructions_executed=0,kernel_sha256=hashlib.sha256((ROOT/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe').read_bytes()).hexdigest())
(ROOT/'outputs/verification/clock-checkpoint-20261123.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
