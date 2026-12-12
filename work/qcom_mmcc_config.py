"""Finite virtual MMCC configuration; no clock lock or engine success.

Register offsets verified against clock-8960.c SW_RESET_{CORE,AHB,AXI}_REG.
Additional donor initialization fields are bounded below. Their synthetic zero
initial state and unconfirmed register identities are not hardware validation.
"""
import json
from pathlib import Path
BASE=0x04000000
PLAN=Path(__file__).resolve().parent/'live-mmcc-plan.json'
# 0x80: documented GFX3D_CC, only donor bank-mode programming bits.
# 0x188: donor-only configuration at 0x85c60fa4..bc; identity unconfirmed.
# Neither profile permits output enable or supplies a ready/lock indication.
MASKS={0x208:0,0x20c:0,0x210:0,0x80:0xff0000,0x188:0x1f}
# Finite configuration-only scenario traced from the original complete donor
# initializer. Unnamed offsets are donor-specific, not claimed as SoC registers
# with verified hardware semantics. No unlisted/status register reads are zeroed.
MASKS.update({0x4c:0,0x130:0xff0000,0x90:0xff0000,0xcc:0,
 0x38:0x7f8,0x98:0xff0000,0x18:0x7f8,0xc0:0xff0000,
 0x16c:0xff0000,0x190:0x1f,0xe8:0,0xe0:0xff0000,0x2c:0x7f8ff,
 0x18c:0x1f,0xec:0xff0000,0x124:0xff,0xf8:0xc0ff0000,
 0x114:0x7f8ff,0x194:0xf,0x104:0xff0000,0x198:0x1f,
 0x118:0,0x110:0xff0000,0x19c:0x1f,0x20:0x7f8ff})
# MAXI_EN bit17 is included in the reference's configuration initialization
# (clock-8x60.c 0x100207f9 and clock-8960.c mask 0x0803ffff).
# Passive latched configuration fields only; branch-enable bits 18+ stay rejected.
MASKS[0x18]|=0x3a801
# Extra passive MAXI fields: bit0 retention, bits11/13/15/16 HWCG,
# and bit17 present in the reference configuration initializer. This yields
# 0x3aff9, matching its configuration pattern without branch enables (18+).
# SAXI_EN reference initialization uses mask 0x3fff for slave-AXI
# HW-gating/force-on/delay configuration. No status or engine output is supplied.
MASKS[0x30]=0x3fff
# Remaining MAXI banks: reference configuration patterns plus explicitly named
# HWCG/retention bits. MAXI2 branch bits24/26 and MAXI4 bits23/25 are excluded.
MASKS[0x20]=0x3a27fcff
MASKS[0x2c]=0x0027fcff
MASKS[0x114]=0x0167fcff
# AHB: SMMU HWCG bit26 and VFE FORCE_CORE_ON bit30 only in AHB_EN;
# AHB_EN2 contains the reference HWCG/retention/delay configuration pattern.
# AHB branch-enable bits in AHB_EN remain excluded.
MASKS[0x8]=(1<<26)|(1<<30)
MASKS[0x38]=0x3c7097f9
# Provisional donor-policy latch: native caller 0x85c3c874..c89a requests bit28
# through its configuration callback. Physical identity is UNCONFIRMED. This
# virtual input/output latch has no status, gate, engine or completion effect.
MASKS[0x8]|=1<<28
# Additional policy fields27/29 occur in reference initialization mask
# 0x6c000103. Their individual identities are not asserted; like bit28 they
# are configuration latches and never modify modeled clock halt/status.
MASKS[0x8]|=(1<<27)|(1<<29)
# Reference MISC configuration profiles (clock-8x60.c initialization), with
# active DSI/VSYNC gates in MISC_CC and HDMI gate bit11 in MISC_CC2 excluded.
MASKS[0x58]=0x017c0400
MASKS[0x5c]=0x70c2e7ff
from mmcc_clock_queries import REGISTERS as QUERY_REGISTERS
READ_ONLY_CONFIG={k:v for k,v in QUERY_REGISTERS.items() if k not in MASKS}
READ_ONLY_CONFIG.update({0x134:'DSI1_PIXEL_MD donor PXO-only scenario',0x138:'DSI1_PIXEL_NS donor PXO-only scenario'})
READ_ONLY_CONFIG.update({0x50:'DSI1_MD donor PXO-only scenario',0x54:'DSI1_NS donor PXO-only scenario'})
MASKS.update({k:0 for k in READ_ONLY_CONFIG})
# Donor DSI escape divider, PXO source only, programmed while disabled.
READ_ONLY_CONFIG.pop(0x11c,None)
MASKS[0x11c]=0xf000
for off in (0xc4,0xc8,0xd0):READ_ONLY_CONFIG.pop(off,None)
MASKS.update({0xc4:0,0xc8:0,0xd0:0xc0000000})
for off in (0x50,0x54):READ_ONLY_CONFIG.pop(off,None)
MASKS.update({0x50:0,0x54:0xc080})
for off in (0x134,0x138):READ_ONLY_CONFIG.pop(off,None)
MASKS.update({0x134:0,0x138:0xf080})
READ_ONLY_CONFIG.pop(0xb0,None)
MASKS[0xb0]=0xf000
MASKS.update({0x208:0x6000,0x20c:0xe8,0x210:0x02200298})
for off in (0x84,0x88,0x8c):READ_ONLY_CONFIG.pop(off,None)
MASKS.update({0x84:0xff,0x88:0xff,0x8c:0xffc03f})
MASKS.update({0xc4:0xffff,0xc8:0xffff,0xd0:0xffffc03f})
MASKS[0xe8]=0x7fff0000
from mmcc_disabled_configs import MASKS as DISABLED_MASKS
for off,mask in DISABLED_MASKS.items():
 READ_ONLY_CONFIG.pop(off,None)
 MASKS[off]=MASKS.get(off,0)|mask
MASKS[0xf8]|=0x2000
# MAXI_EN5 at0x244 (clock-8960.c). Declared disabled reset input only;
# active branch/HWCG requests remain rejected until separately modeled.
MASKS[0x244]=0
MASKS[0x208]|=0x182f0
MASKS[0x20c]|=0x4407
MASKS[0x210]|=0x29044

MASKS[0x20c]|=1<<17
MASKS[0x210]|=(1<<8)|(1<<18)|(1<<28)|(1<<29)|(1<<31)
MASKS[0x214]=1<<2
MASKS[0x238]=(1<<13)|(1<<12)|(1<<10)|(1<<9)|(1<<8)|0x77
MASKS[0x58]|=(1<<26)|(1<<25)|(1<<13)|(1<<12)
MASKS[0x210]|=(1<<26)|(1<<27)|(1<<30)
MASKS[0x214]|=3
READ_ONLY_CONFIG.pop(0x238,None)

class MmccConfig:
 def __init__(self,clock=None):
  self.registers={off:0 for off in MASKS}
  self.record=dict(base=hex(BASE),scope='Virtual reset register configuration only; no physical clocks or engine operation',accesses=[],errors=[])
  self.record['read_only_disabled_configuration']={hex(k):v for k,v in READ_ONLY_CONFIG.items()}
  from mmcc_disabled_pll import MmccDisabledPll
  self.pll_model=MmccDisabledPll();self.record['disabled_plls']=self.pll_model.record
  from mmcc_footswitch_status import FootswitchStatus
  self.power_model=FootswitchStatus(self.registers);self.record['footswitch_status']=self.power_model.record
  self.clock_model=None
  self.mdp_clock=None
  self.mdp_ahb_clock=None
  self.mdp_axi_clock=None
  self.mdp_lut_clock=None
  self.vsync_clock=None
  self.dsi_pxo_clock=None
  self.dsi_ahb_clocks={}
  self.dsi_byte_clock=None
  self.dsi_escape_clock=None
  self.dsi_pixel_clock=None
  self.display_power=None
  self.gfx3d_clock=None
  self.rot_core_clock=None
  if clock is not None:
   from mmcc_rot_ahb_clock import RotAhbClock
   self.clock_model=RotAhbClock(clock);self.record['rot_ahb_clock']=self.clock_model.record
   from mmcc_mdp_mnd_clock import MdpMndClock
   self.mdp_clock=MdpMndClock(self.registers,clock,self.pll_model);self.record['mdp_clock']=self.mdp_clock.record
   from mmcc_mdp_ahb_clock import MdpAhbClock
   self.mdp_ahb_clock=MdpAhbClock(clock);self.record['mdp_ahb_clock']=self.mdp_ahb_clock.record
   from mmcc_mdp_axi_clock import MdpAxiClock
   self.mdp_axi_clock=MdpAxiClock(clock);self.record['mdp_axi_clock']=self.mdp_axi_clock.record
   from mmcc_mdp_lut_clock import MdpLutClock
   self.mdp_lut_clock=MdpLutClock(self.mdp_clock,clock);self.record['mdp_lut_clock']=self.mdp_lut_clock.record
   from mmcc_vsync_clock import VsyncClock
   self.vsync_clock=VsyncClock(self.registers,clock);self.record['vsync_clock']=self.vsync_clock.record
   from mmcc_dsi_pxo_clock import DsiPxoClock
   self.dsi_pxo_clock=DsiPxoClock(self.registers,clock);self.record['dsi_pxo_clock']=self.dsi_pxo_clock.record
   from mmcc_dsi_ahb_clocks import DsiMasterAhb,DsiSlaveAhb
   self.dsi_ahb_clocks={'master':DsiMasterAhb(clock),'slave':DsiSlaveAhb(clock)}
   self.record['dsi_ahb_clocks']={k:v.record for k,v in self.dsi_ahb_clocks.items()}
   from mmcc_dsi_byte_pxo_clock import DsiBytePxoClock
   self.dsi_byte_clock=DsiBytePxoClock(self.registers,clock);self.record['dsi_byte_clock']=self.dsi_byte_clock.record
   from mmcc_dsi_escape_pxo_clock import DsiEscapePxoClock
   self.dsi_escape_clock=DsiEscapePxoClock(self.registers,clock);self.record['dsi_escape_clock']=self.dsi_escape_clock.record
   from mmcc_dsi_pixel_pxo_clock import DsiPixelPxoClock
   self.dsi_pixel_clock=DsiPixelPxoClock(self.registers,clock);self.record['dsi_pixel_clock']=self.dsi_pixel_clock.record
   from mmcc_mdp_power import MdpPower
   self.display_power=MdpPower(self.registers,clock);self.power_model.mdp=self.display_power;self.record['display_power']=self.display_power.record
   self.power_model.record['timed_domains']=['VDD_MDP'];self.power_model.record['power_transitions_supported']=True
   self.power_model.record['domains']['VDD_MDP']=dict(control='0x190',status_bit=4,donor_predicate_rva='0x22c38',initial_enabled=False)
   from mmcc_gfx3d_clock import Gfx3dClock
   self.gfx3d_clock=Gfx3dClock(self.registers,clock,self.pll_model);self.record['gfx3d_clock']=self.gfx3d_clock.record
   from mmcc_rot_core import RotCoreClock
   self.rot_core_clock=RotCoreClock(self.registers,clock,self.pll_model);self.record['rot_core_clock']=self.rot_core_clock.record
   from mmcc_gfx_axi_clock import GfxAxiClock
   self.gfx_axi_clock=GfxAxiClock(self.registers,clock);self.record['gfx_axi_clock']=self.gfx_axi_clock.record
   from mmcc_gfx_axi_clock import VcodecAxiClock
   self.vcodec_axi_clock=VcodecAxiClock(self.registers,clock);self.record['vcodec_axi_clock']=self.vcodec_axi_clock.record
   from mmcc_gfx_axi_clock import VcodecAxiAClock,VcodecAxiBClock
   self.vcodec_axi_extra={'A':VcodecAxiAClock(self.registers,clock),'B':VcodecAxiBClock(self.registers,clock)}
   self.record['vcodec_axi_extra']={k:v.record for k,v in self.vcodec_axi_extra.items()}
   from mmcc_gfx_axi_clock import AuxAxiClock
   self.aux_axi_clocks={name:AuxAxiClock(name,self.registers,clock) for name in AuxAxiClock.PROFILES}
   self.record['aux_axi_clocks']={k:v.record for k,v in self.aux_axi_clocks.items()}
 def access(self,offset,size,write=False,value=0):
  camera_mux=getattr(self,'camera_mux',None)
  if camera_mux is not None and offset in (0x58,0x238):camera_mux.settle()
  for csi in getattr(self,'csi_clocks',{}).values():
   if csi.owns(offset):
    if size!=4:raise RuntimeError('Unsupported CSI clock width')
    if write:csi.write(offset,value)
    return csi.read(offset)
  for extra in getattr(self,'extra_power',{}).values():
   if offset==extra.control_offset:
    if size!=4:raise RuntimeError('Unsupported additional GFS width')
    if write:extra.write(value)
    return extra.read()
  vcodec=getattr(self,'vcodec_clock',None)
  if vcodec is not None and vcodec.owns(offset):
   if size!=4:raise RuntimeError('Unsupported VCODEC width')
   if write:vcodec.write(offset,value)
   return vcodec.read(offset)
  vpe=getattr(self,'vpe_clock',None)
  if vpe is not None and vpe.owns(offset):
   if size!=4:raise RuntimeError('Unsupported VPE clock width')
   if write:vpe.write(offset,value)
   return vpe.read(offset)
  if vpe is not None and offset==vpe.status_offset and size==4 and not write:
   gpu=getattr(self,'gfx3d_clock',None);jpeg=getattr(self,'ijpeg_clock',None)
   return vpe.status() & (gpu.status() if gpu is not None else 0xffffffff) & (jpeg.status() if jpeg is not None else 0xffffffff)
  vfe=getattr(self,'vfe_clock',None)
  if vfe is not None and vfe.owns(offset):
   if size!=4:raise RuntimeError('Unsupported VFE clock width')
   if write:vfe.write(offset,value)
   return vfe.read(offset)
  gfx3d_power=getattr(self,'gfx3d_power',None)
  if gfx3d_power is not None and offset==gfx3d_power.control_offset:
   if size!=4:raise RuntimeError('Unsupported GFX3D power width')
   if write:gfx3d_power.write(value)
   return gfx3d_power.read()
  vpe_power=getattr(self,'vpe_power',None)
  if vpe_power is not None and offset==vpe_power.control_offset:
   if size!=4:raise RuntimeError('Unsupported VPE power width')
   if write:vpe_power.write(value)
   return vpe_power.read()
  vfe_power=getattr(self,'vfe_power',None)
  if vfe_power is not None and offset==vfe_power.control_offset:
   if size!=4:raise RuntimeError('Unsupported VFE power width')
   if write:vfe_power.write(value)
   return vfe_power.read()
  jpeg_power=getattr(self,'ijpeg_power',None)
  if jpeg_power is not None and offset==jpeg_power.control_offset:
   if size!=4:raise RuntimeError('Unsupported IJPEG power width')
   if write:jpeg_power.write(value)
   return jpeg_power.read()
  ijpeg=getattr(self,'ijpeg_clock',None)
  if ijpeg is not None and ijpeg.owns(offset):
   if size!=4:raise RuntimeError('Unsupported IJPEG clock width')
   if write:ijpeg.write(offset,value)
   return ijpeg.read(offset)
  gfx_axi=getattr(self,'gfx_axi_clock',None)
  vcodec_axi=getattr(self,'vcodec_axi_clock',None)
  vcodec_extra=getattr(self,'vcodec_axi_extra',{})
  aux_axi=getattr(self,'aux_axi_clocks',{})
  if vcodec_extra and size==4 and offset==0x1e8 and not write:
   result=__import__('functools').reduce(int.__and__,(c.status(offset) for c in getattr(self,'csi_clocks',{}).values()),0xffffffff)
   for branch in vcodec_extra.values():result&=branch.status()
   return result
  if gfx_axi is not None and size==4 and offset==gfx_axi.status_offset and not write:return gfx_axi.status()
  rot_core=getattr(self,'rot_core_clock',None)
  gpu=getattr(self,'gfx3d_clock',None)
  if gpu is not None and size==4 and offset==gpu.status_offset and not write:return gpu.status() & (ijpeg.status() if ijpeg is not None else 0xffffffff)
  dsi_pixel=getattr(self,'dsi_pixel_clock',None)
  dsi=getattr(self,'dsi_pxo_clock',None)
  mdp=getattr(self,'mdp_clock',None)
  if size==4 and mdp is not None and offset==mdp.status_offset and not write:return mdp.status() & (dsi.status() if dsi is not None else 0xffffffff) & (dsi_pixel.status() if dsi_pixel is not None else 0xffffffff) & (rot_core.status() if rot_core is not None else 0xffffffff) & (vcodec.status() if vcodec is not None else 0xffffffff)
  pll=getattr(self,'pll_model',None)
  if size==4 and pll is not None and pll.owns(offset):return pll.access(offset,write,value)
  power=getattr(self,'power_model',None)
  if power is not None and offset==power.offset and size==4 and not write:
   result=power.status();self.record['accesses'].append(dict(offset=hex(offset),write=False,value=result));return result
  dsi_byte=getattr(self,'dsi_byte_clock',None)
  vsync=getattr(self,'vsync_clock',None)
  if vsync is not None and offset==vsync.status_offset and size==4 and not write:return __import__('functools').reduce(int.__and__,(c.status(offset) for c in getattr(self,'csi_clocks',{}).values()),0xffffffff) & vsync.status() & (dsi_byte.status() if dsi_byte is not None else 0xffffffff) & (vfe.status() if vfe is not None else 0xffffffff)
  dsi_escape=getattr(self,'dsi_escape_clock',None)
  mdp_lut=getattr(self,'mdp_lut_clock',None)
  if mdp_lut is not None and offset==mdp_lut.status_offset and size==4 and not write:return mdp_lut.status() & (dsi_escape.status() if dsi_escape is not None else 0xffffffff)
  mdp_axi=getattr(self,'mdp_axi_clock',None)
  if mdp_axi is not None and offset==mdp_axi.status_offset and size==4 and not write:
   result=mdp_axi.status() & (vcodec_axi.status() if vcodec_axi is not None else 0xffffffff)
   for branch in aux_axi.values():result&=branch.status()
   return result
  dsi_ahb={**getattr(self,'dsi_ahb_clocks',{}),**getattr(self,'aux_ahb_clocks',{})}
  mdp_ahb=getattr(self,'mdp_ahb_clock',None)
  gate=getattr(self,'clock_model',None)
  if gate is not None and offset==gate.status_offset and size==4 and not write:
   result=gate.status() & (mdp_ahb.status() if mdp_ahb is not None else 0xffffffff)
   for extra in dsi_ahb.values():result&=extra.status()
   self.record['accesses'].append(dict(offset=hex(offset),write=False,value=result));return result
  display_power=getattr(self,'display_power',None)
  allowed=MASKS.get(offset,0)
  for branch in aux_axi.values():
   if offset==branch.control_offset:allowed|=branch.enable_mask
  for branch in vcodec_extra.values():
   if offset==branch.control_offset:allowed|=branch.enable_mask
  if vcodec_axi is not None and offset==vcodec_axi.control_offset:allowed|=vcodec_axi.enable_mask
  if gfx_axi is not None and offset==gfx_axi.control_offset:allowed|=gfx_axi.enable_mask
  if rot_core is not None and offset==rot_core.control_offset:allowed|=rot_core.enable_mask
  if gpu is not None and offset==gpu.control_offset:allowed|=gpu.enable_mask
  if display_power is not None and offset==display_power.control_offset:allowed|=display_power.control_mask
  if dsi_pixel is not None and offset==dsi_pixel.control_offset:allowed|=dsi_pixel.enable_mask
  if dsi_escape is not None and offset==dsi_escape.control_offset:allowed|=dsi_escape.enable_mask
  if dsi_byte is not None and offset==dsi_byte.control_offset:allowed|=dsi_byte.enable_mask
  for extra in dsi_ahb.values():
   if offset==extra.control_offset:allowed|=extra.enable_mask
  if dsi is not None and offset==dsi.control_offset:allowed|=dsi.enable_mask
  if vsync is not None and offset==vsync.control_offset:allowed|=vsync.enable_mask
  if mdp_lut is not None and offset==mdp_lut.control_offset:allowed|=mdp_lut.enable_mask
  if mdp_axi is not None and offset==mdp_axi.control_offset:allowed|=mdp_axi.enable_mask
  if mdp_ahb is not None and offset==mdp_ahb.control_offset:allowed|=mdp_ahb.enable_mask
  if mdp is not None and offset==mdp.control_offset:allowed|=mdp.enable_mask
  if gate is not None and offset==gate.control_offset:allowed|=gate.enable_mask
  if size!=4 or offset not in self.registers or (write and (offset in READ_ONLY_CONFIG or value&~allowed)):
   self.record['errors'].append(dict(offset=hex(offset),size=size,write=write,value=value))
   raise RuntimeError('Unmodeled MMCC '+('write' if write else 'read')+' '+hex(offset)+' value '+hex(value))
  if write:
   from mmcc_disabled_configs import OFFSETS as disabled_offsets,validate as validate_disabled
   if offset in disabled_offsets:validate_disabled(self.registers,offset,value)
   if rot_core is not None and offset==0xe8:rot_core.configure(offset,value)
   if rot_core is not None and offset==rot_core.control_offset:rot_core.validate_control(value)
   if gpu is not None and offset in (0x84,0x88,0x8c):gpu.configure(offset,value)
   if gpu is not None and offset==gpu.control_offset:gpu.validate_control(value)
   if dsi_byte is not None and offset==0xb0:dsi_byte.configure(value)
   if dsi_pixel is not None and offset in (0x134,0x138):dsi_pixel.configure(offset,value)
   if dsi is not None and offset in (0x50,0x54):dsi.configure(offset,value)
   if mdp is not None and offset in (0xc4,0xc8,0xd0):mdp.configure(offset,value)
   if dsi_escape is not None and offset==0x11c:dsi_escape.configure(value)
   if dsi_pixel is not None and offset==dsi_pixel.control_offset:dsi_pixel.validate(value)
   if dsi_escape is not None and offset==dsi_escape.control_offset:dsi_escape.validate(value)
   if dsi_byte is not None and offset==dsi_byte.control_offset:dsi_byte.validate(value)
   if dsi is not None and offset==dsi.control_offset:dsi.validate(value)
   if mdp is not None and offset==mdp.control_offset:mdp.validate_control(value)
   self.registers[offset]=value
   if camera_mux is not None and offset in (0x58,0x238):camera_mux.request()
   if rot_core is not None and offset in (0xe0,0xe8):rot_core.request(self.registers[0xe0])
   if gpu is not None and offset==gpu.control_offset:gpu.request(value)
   if display_power is not None and offset==display_power.control_offset:display_power.request(value)
   if offset in (0x208,0x20c,0x210,0x214):
    from mmcc_reset_lines import reset_snapshot
    self.record['reset_lines']=reset_snapshot(self.registers)
   if dsi_pixel is not None and offset==dsi_pixel.control_offset:dsi_pixel.request(value)
   if dsi_escape is not None and offset==dsi_escape.control_offset:dsi_escape.request(value)
   if dsi_byte is not None and offset==dsi_byte.control_offset:dsi_byte.request(value)
   for extra in dsi_ahb.values():
    if offset==extra.control_offset:extra.request(bool(value&extra.enable_mask))
   if dsi is not None and offset==dsi.control_offset:dsi.request(value)
   if vsync is not None and offset==vsync.control_offset:vsync.request(bool(value&vsync.enable_mask))
   if mdp_lut is not None and offset==mdp_lut.control_offset:mdp_lut.request(bool(value&mdp_lut.enable_mask))
   if mdp_axi is not None and offset==mdp_axi.control_offset:mdp_axi.request(bool(value&mdp_axi.enable_mask))
   if gfx_axi is not None and offset==gfx_axi.control_offset:gfx_axi.request(bool(value&gfx_axi.enable_mask))
   if vcodec_axi is not None and offset==vcodec_axi.control_offset:vcodec_axi.request(bool(value&vcodec_axi.enable_mask))
   for branch in vcodec_extra.values():
    if offset==branch.control_offset:branch.request(bool(value&branch.enable_mask))
   for branch in aux_axi.values():
    if offset==branch.control_offset:branch.request(bool(value&branch.enable_mask))
   if mdp_ahb is not None and offset==mdp_ahb.control_offset:mdp_ahb.request(bool(value&mdp_ahb.enable_mask))
   if mdp is not None and offset==mdp.control_offset:mdp.request(value)
   if gate is not None and offset==gate.control_offset:gate.request(bool(value&gate.enable_mask))
  result=self.registers[offset];self.record['accesses'].append(dict(offset=hex(offset),write=write,value=value if write else result));return result
 def read(self,u,offset,size,data):return self.access(offset,size)
 def write(self,u,offset,size,value,data):self.access(offset,size,True,value)
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u']
 if p['expected_estimate']!=g['kernel_instruction_estimate'] or g.get('kernel_debug_events') or g.get('mmcc_model'):raise ValueError('MMCC checkpoint mismatch')
 from armv7_mmu import debug_read
 from arm_fault_diagnostics import describe_mapping
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
 if u.reg_read(UC_ARM_REG_PC)!=0x85c4d1e0 or u.reg_read(UC_ARM_REG_R0)!=0x86c00210 or u.reg_read(UC_ARM_REG_R1)!=0 or debug_read(u,0x85c4d1e0,4)!=bytes.fromhex('01607047'):raise ValueError('Not verified native MMCC reset store')
 if int(describe_mapping(u,0x86c00210,True,4).get('physical_address','0'),16)!=BASE+0x210:raise ValueError('Unexpected MMCC mapping')
 if any(a<BASE+4096 and BASE<=b for a,b,_ in u.mem_regions()):raise ValueError('MMCC overlaps existing memory')
 m=MmccConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None)
 g['mmcc_model']=m;g['out']['mmcc_model']=m.record
 PLAN.rename(PLAN.with_suffix('.applied.json'))

def apply_upgrade(g):
 path=Path(__file__).resolve().parent/'live-mmcc-upgrade.json'
 if not path.exists():return
 p=json.loads(path.read_text());m=g.get('mmcc_model')
 if m is None or p['expected_estimate']!=g['kernel_instruction_estimate'] or g.get('kernel_debug_events'):raise ValueError('MMCC upgrade checkpoint mismatch')
 import importlib,qcom_mmcc_config
 new=importlib.reload(qcom_mmcc_config).MmccConfig
 old=type(m)
 if old.access.__closure__ or new.access.__closure__:raise ValueError('MMCC callback closure mismatch')
 old.access.__code__=new.access.__code__
 for off in MASKS:m.registers.setdefault(off,0)
 m.record['scope']='Finite virtual MMCC donor configuration scenario; initial zero state and some register identities are unverified; stores latch only; no clock frequency, lock/status or engine operation'
 m.record['configuration_masks']={hex(k):hex(v) for k,v in MASKS.items()}
 path.rename(path.with_suffix('.applied.json'))
