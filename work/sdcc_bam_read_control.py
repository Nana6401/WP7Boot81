"""Attach bounded read-only SDCC1/DML/BAM DMA without changing the held CPU."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R4
PLAN=Path(__file__).resolve().parent/'live-sdcc-bam-read.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];d=m.dml;ic=g['gic_model'];b=g['cold_bam_models']['0x12402000']
 if g['kernel_instruction_estimate']!=1512996216 or g.get('kernel_debug_events') or d.backend is not None or m.pending_command is not None or d.regs[0]!=0x31 or d.regs[0x24]!=512 or d.regs[0x28]!=512 or u.reg_read(UC_ARM_REG_PC)!=0x803ae6d2 or describe_mapping(u,u.reg_read(UC_ARM_REG_R4)+12,True,4).get('physical_address')!='0x1240080c':raise ValueError('SDCC BAM read checkpoint mismatch')
 def state():return (architectural_state(u),g['instruction_clock'].now(),dict(m.regs),dict(d.regs),copy.deepcopy((b.pipes,b.fifos,b.state,ic.pending,ic.active,ic.levels)))
 before=state()
 import qcom_sdcc_idle,qcom_bam_control,sdcc_dml
 host=importlib.reload(qcom_sdcc_idle).SdccIdle;bam=importlib.reload(qcom_bam_control).BamControl;dml=importlib.reload(sdcc_dml).Dml
 for name in ('write','poll','reset'):getattr(type(m),name).__code__=getattr(host,name).__code__
 for name in ('read','write'):getattr(type(b),name).__code__=getattr(bam,name).__code__
 type(d).access.__code__=dml.access.__code__
 from sdcc_bam_read import BamRead
 engine=BamRead(g,b,m);m.dma_backend=engine;d.backend=engine;b.dma_backend=engine;m.dma_armed=False
 m.record['bam_read_dma']=engine.record;b.record['sdcc_read_dma']=engine.record
 g['out']['sdcc_bam_read_upgrade']=dict(fix=68,checkpoint=g['kernel_instruction_estimate'],scope=engine.record['scope'],irq=130,card_writes=False)
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))


def apply_routing_plan(g):
 path=PLAN.with_name('live-sdcc-bam-routing.json')
 if not path.exists():return
 u=g['u'];m=g['sdcc_idle'];engine=m.dma_backend
 if g['kernel_instruction_estimate']!=1512996218 or u.reg_read(UC_ARM_REG_PC)!=0x803ae6d2 or m.dml.regs[0x1c]!=1 or engine.stage is not None or engine.queue is not None:raise ValueError('BAM producer routing checkpoint mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.dml.regs))
 import sdcc_bam_read
 cls=importlib.reload(sdcc_bam_read).BamRead
 for name in ('start','doorbell'):getattr(type(engine),name).__code__=getattr(cls,name).__code__
 engine.record['scope']=sdcc_bam_read.__doc__
 g['out']['bam_producer_routing']=dict(checkpoint=g['kernel_instruction_estimate'],scope='Read producer pipe derives from DML_PIPE_ID, currently1; no hardcoded pipe0 or fabricated descriptor state')
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.dml.regs))
 path.rename(path.with_suffix('.applied.json'))


def apply_event_read_plan(g):
 path=PLAN.with_name('live-bam-event-read.json')
 if not path.exists():return
 u=g['u'];engine=g['sdcc_idle'].dma_backend;b=engine.bam
 if g['kernel_instruction_estimate']!=1513003665 or u.reg_read(UC_ARM_REG_PC)!=0x803ae57a or engine.queue is not None or engine.stage['pipe']!=1:raise ValueError('BAM event RMW checkpoint mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),copy.deepcopy(b.fifos))
 import qcom_bam_control,sdcc_bam_read
 cls=importlib.reload(qcom_bam_control).BamControl;eng=importlib.reload(sdcc_bam_read).BamRead
 type(b).read.__code__=cls.read.__code__;type(engine).doorbell.__code__=eng.doorbell.__code__
 g['out']['bam_event_register_readback']=dict(checkpoint=g['kernel_instruction_estimate'],scope='Native event-register RMW reads the last accepted producer offset; consumer advances only after data transfer')
 assert before==(architectural_state(u),g['instruction_clock'].now(),copy.deepcopy(b.fifos))
 path.rename(path.with_suffix('.applied.json'))
