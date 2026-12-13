"""Read-only inspection of the retained SLIMbus stop."""
def apply(g):
 from unicorn.arm_const import UC_ARM_REG_PC
 from armv7_mmu import debug_read
 b=g['cold_bam_models']['0x28084000']
 return {'state':b.state,'pipes':b.pipes,'fifos':b.fifos,'record_tail':{k:v[-8:] if isinstance(v,list) else v for k,v in b.record.items() if k not in ('pipes','fifos','dma')},'pc_bytes':debug_read(g['u'],g['u'].reg_read(UC_ARM_REG_PC),8).hex(),'backend':b.dma_backend.record}
