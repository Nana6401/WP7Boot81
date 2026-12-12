"""Explicit absent secure-power service; never reports successful collapse."""
import ast,json
from pathlib import Path
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_R0,UC_ARM_REG_R2
SIGNATURE=bytes.fromhex('42f20000c0f24000f0f700807047')
PLAN=Path(__file__).with_name('live-scm-power-4500m.json')

def reject_power(u,g,number):
 from armv7_mmu import debug_read
 if number!=13:return False
 pc=u.reg_read(UC_ARM_REG_PC);cpsr=u.reg_read(UC_ARM_REG_CPSR)
 if pc!=0x85c661dc or cpsr&31!=0x13 or not cpsr&32 or cpsr&((0x3f<<10)|(3<<25)) or g.get('kernel_debug_events'):return False
 if debug_read(u,pc-12,14)!=SIGNATURE or u.reg_read(UC_ARM_REG_R0)!=0x402000 or u.reg_read(UC_ARM_REG_R2) not in (0,1):return False
 record=g['out'].setdefault('scm_power_service',dict(total=0,events=[],capability='Power collapse unavailable in this virtual monitor; SCM_EOPNOTSUPP=-4'))
 limit=record.get('request_limit',4096)
 if type(limit) is not int or not 4096<=limit<=65536:raise RuntimeError('Invalid SCM diagnostic request limit')
 if record['total']>=limit:raise RuntimeError('Bounded unsupported SCM power requests reached')
 record['total']+=1;record['events'].append(dict(pc=hex(pc),command='0x402000',flag=u.reg_read(UC_ARM_REG_R2),result=-4,power_collapsed=False))
 del record['events'][:-128]
 u.reg_write(UC_ARM_REG_R0,0xfffffffc)
 return True

def apply_plan(g):
 if not PLAN.exists():return
 if json.loads(PLAN.read_text())!={'count':4252971208} or g['kernel_instruction_estimate']!=4252971208 or g['out']['stop_reason']!='Unsupported native CPU exception 13 at 0x85c661dc':raise ValueError('SCM boundary mismatch')
 tree=ast.parse(Path(g['__file__']).read_text());node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='kernel_exception')
 scope={};exec(compile(ast.Module(body=[node],type_ignores=[]),g['__file__'],'exec'),scope)
 old=g['kernel_exception'];new=scope['kernel_exception']
 if old.__closure__ or new.__closure__ or old.__code__.co_argcount!=new.__code__.co_argcount:raise ValueError('SCM dispatcher ABI mismatch')
 if not reject_power(g['u'],g,13):raise ValueError('Unverified pending SCM instruction')
 old.__code__=new.__code__
 PLAN.rename(PLAN.with_suffix('.applied.json'))
