"""Bounded bit6-only GCC HWCG configuration profile; no branch enable/status.

Reference entries follow clock-8960.c hwcg_reg/hwcg_mask. USB FS entries
are donor-specific virtual latches observed through its bit6 policy callback;
their physical HWCG support is not established by the Linux reference.
"""
REGISTERS={0x25a0:'PMEM_ACLK_CTL',0x2724:'CE1_CORE_CLK_CTL',0x25c0:'DMA_BAM_HCLK_CTL',0x2700:'TSIF_HCLK_CTL',0x2900:'USB_HS1_HCLK_CTL',0x2208:'ADM0_PBUS_CLK_CTL',0x27e0:'RPM_MSG_RAM_HCLK_CTL',0x2960:'DONOR_USB_FS1_HCLK_CTL',0x2980:'DONOR_USB_FS2_HCLK_CTL'}
REGISTERS.update({0x29c0+0x20*n:f'GSBI{n+1}_HCLK_CTL' for n in range(12)})
