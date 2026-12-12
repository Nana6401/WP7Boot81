"""Read-only synthetic EXT_CSD through a real draining PIO FIFO."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2
PLAN=Path(__file__).resolve().parent/'live-mmc-extcsd.json'
def make_ext_csd(sectors):
 if not 0<sectors<1<<32:raise ValueError('MMC sector capacity out of bounds')
 data=bytearray(512);data[192]=5;data[194]=2;data[196]=1;data[212:216]=sectors.to_bytes(4,'little');data[224]=1
 return data
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];card=m.card;ic=g['gic_model'];disk=g['disk']
 if g['kernel_instruction_estimate']!=1457593687 or g.get('kernel_debug_events') or card.state!='transfer' or hasattr(card,'ext_csd') or m.pending_command is not None or m.regs[0x28]!=512 or m.regs[0x2c]!=0x2002 or u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0x2003:raise ValueError('MMC EXT_CSD checkpoint mismatch')
 if type(disk).__name__!='FfuDisk' or not disk.info['read_only'] or disk.size%512:raise ValueError('Not the existing verified read-only FFU disk view')
 def state():return (architectural_state(u),g['instruction_clock'].now(),dict(m.regs),card.state,copy.deepcopy((ic.pending,ic.active,ic.levels)))
 before=state()
 import virtual_mmc_identification,qcom_sdcc_idle
 updated=importlib.reload(virtual_mmc_identification);host=importlib.reload(qcom_sdcc_idle).SdccIdle
 type(card).prepare.__code__=updated.MmcIdentification.prepare.__code__
 for name in ('write','read','reset','poll','update_irq'):getattr(type(m),name).__code__=getattr(host,name).__code__
 from sdcc_read_fifo import ReadFifo
 m.fifo=ReadFifo();m.record['pio_fifo']=m.fifo.record
 card.ext_csd=make_ext_csd(disk.size//512);card.media=disk
 card.record['ext_csd']=dict(origin='Explicit virtual MMC4.41 configuration; capacity from the existing read-only donor FFU view',revision=5,sector_bytes=512,sectors=disk.size//512,card_type=1,media=dict(disk.info),partition_support=0,boot_partitions=0,hs_timing=0,bus_width=0)
 g['out']['mmc_extcsd_upgrade']=dict(fix=63,checkpoint=g['kernel_instruction_estimate'],scope=__doc__,configuration=card.record['ext_csd'])
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))


def apply_stuff_plan(g):
 path=PLAN.with_name('live-mmc-extcsd-stuff.json')
 if not path.exists():return
 u=g['u'];m=g['sdcc_idle']
 if g['kernel_instruction_estimate']!=1457594131 or u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0x1448 or m.regs[8]!=0xcccc0000 or m.card.state!='transfer' or m.pending_command is not None:raise ValueError('EXT_CSD stuff-field checkpoint mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.regs),m.card.state)
 import virtual_mmc_identification
 cls=importlib.reload(virtual_mmc_identification).MmcIdentification
 type(m.card).prepare.__code__=cls.prepare.__code__
 g['out']['extcsd_stuff_field_fix']=dict(checkpoint=g['kernel_instruction_estimate'],scope='SEND_EXT_CSD argument is a stuff field; preserve the native RCA-valued argument and return the selected card configuration')
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.regs),m.card.state)
 path.rename(path.with_suffix('.applied.json'))
