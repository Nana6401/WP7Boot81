"""Finite display reset controls; deassertion does not imply engine completion.

Mappings from clock-8960.c branch reset descriptors. Resets hold peripheral
logic, not clock inputs. No display/TV/DSI engine or DMA backend is supplied.
"""
LINES={'ijpeg_axi':(0x208,14),'ijpeg_ahb':(0x20c,7),'ijpeg_core':(0x210,9),'mdp_axi':(0x208,13),'mdp_ahb':(0x20c,3),'dsi1_master_ahb':(0x20c,6),'dsi1_slave_ahb':(0x20c,5),'mdp_core':(0x210,21),'tv_core':(0x210,4),'vsync':(0x210,3),'dsi1_core':(0x210,7),'dsi2_core':(0x210,25)}
LINES.update({'gfx3d_axi': (520, 16), 'vcodec_axi4': (520, 4), 'vcodec_axi5': (520, 5), 'vcodec_axi7': (520, 7), 'rot_axi': (520, 6), 'vfe_axi': (520, 9), 'vpe_axi': (520, 15), 'gfx3d_ahb': (524, 10), 'vcodec_ahb': (524, 1), 'rot_ahb': (524, 2), 'vfe_ahb': (524, 0), 'vpe_ahb': (524, 14), 'gfx3d_core': (528, 12), 'vcodec_core': (528, 6), 'rot_core': (528, 2), 'vfe_core': (528, 15), 'vpe_core': (528, 17)})

LINES.update({'csi_ahb':(0x20c,17),'csi0_core':(0x210,8),'csi1_core':(0x210,18),'csi2_core':(0x214,2),'csi0_phy':(0x210,29),'csi1_phy':(0x210,28),'csi2_phy':(0x210,31)})

LINES.update({'csi_pix':(0x210,26),'csi_pix1':(0x210,30),'csi_rdi':(0x210,27),'csi_rdi1':(0x214,1),'csi_rdi2':(0x214,0)})

def reset_snapshot(registers):return {name:bool(registers[off]&(1<<bit)) for name,(off,bit) in LINES.items()}
