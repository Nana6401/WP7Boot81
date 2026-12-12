"""Drop only R0/LR sampling from the owned block observer, not guest execution."""
import ast,copy,json,hashlib,dis
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/'work/live-block-trace-plan.json'

def function_code(compact=False,source=None):
 source=Path(source).resolve() if source else ROOT/'work/probe_efi_entry.py'
 if ROOT not in source.parents or source.name!='probe_efi_entry.py':raise ValueError('Observer source outside owned workspace')
 tree=ast.parse(source.read_text())
 matches=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='kernel_block']
 if len(matches)!=1:raise ValueError('Ambiguous block observer source')
 node=copy.deepcopy(matches[0]);statement=node.body[1]
 if node.decorator_list or node.args.defaults or node.returns or any(a.annotation for a in node.args.args):raise ValueError('Unexpected observer definition expressions')
 expected="kernel_blocks.append(dict(pc=hex(address), r0=hex(u.reg_read(UC_ARM_REG_R0)), lr=hex(u.reg_read(UC_ARM_REG_LR))))"
 if ast.dump(statement,include_attributes=False)!=ast.dump(ast.parse(expected).body[0],include_attributes=False):raise ValueError('Observer logging statement changed')
 if compact:statement.value.args[0].keywords=statement.value.args[0].keywords[:1]
 # Python 3.12 specializes calls through a name imported in the enclosing
 # module. Preserve that compilation context for time.perf_counter, rather
 # than weakening the exact bytecode check (NULL placement otherwise differs).
 module=ast.fix_missing_locations(ast.Module(body=[ast.Import(names=[ast.alias(name='time')]),node],type_ignores=[]));namespace={}
 exec(compile(module,'owned block observer','exec'),namespace)
 return namespace['kernel_block'].__code__

def audit(g):
 old=g['kernel_block'].__code__;fields=['co_code','co_consts','co_names','co_varnames','co_freevars','co_cellvars'];rows=[]
 candidates=[ROOT/'work/probe_efi_entry.py',*(ROOT/'outputs/bootloader/emulator').rglob('probe_efi_entry.py')]
 for path in candidates:
  try:
   candidate=function_code(source=path);different=[f for f in fields if getattr(old,f)!=getattr(candidate,f)]
   row=dict(source=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),different_fields=different,exact_match=not different)
   if path==ROOT/'work/probe_efi_entry.py':
    row['bytecode_lengths']=[len(old.co_code),len(candidate.co_code)]
    row['byte_differences']=[[i,a,b] for i,(a,b) in enumerate(zip(old.co_code,candidate.co_code)) if a!=b][:40]
    left=list(dis.get_instructions(old));right=list(dis.get_instructions(candidate))
    row['instruction_lengths']=[len(left),len(right)]
    row['instruction_differences']=[dict(index=i,held=[a.offset,a.opname,a.argrepr],source=[b.offset,b.opname,b.argrepr]) for i,(a,b) in enumerate(zip(left,right)) if (a.opname,a.argval)!=(b.opname,b.argval)][:20]
   rows.append(row)
  except (ValueError,SyntaxError,UnicodeError) as error:rows.append(dict(source=str(path),error=str(error)))
 return dict(held_filename=old.co_filename,held_first_line=old.co_firstlineno,held_bytecode_sha256=hashlib.sha256(old.co_code).hexdigest(),held_names=list(old.co_names),held_locals=list(old.co_varnames),held_constants=[repr(x) for x in old.co_consts],candidates=rows,scope='Read-only host observer source audit; no CPU/code/clock changes')

def apply_plan(g,plan=None):
 if plan is None:
  if not PLAN.exists():return None
  plan=json.loads(PLAN.read_text())
 if g['out'].get('compact_block_trace',{}).get('plan_id')==plan.get('plan_id'):return None
 if plan.get('checkpoint_instructions')!=g['kernel_instruction_estimate'] or g.get('kernel_debug_events'):raise ValueError('Block-trace plan does not match held CPU')
 if plan.get('mode')=='audit':
  g['out']['block_observer_audit']=audit(g);return g['out']['block_observer_audit']
 held=g['kernel_block'];original=function_code(source=plan.get('source'));replacement=function_code(True,source=plan.get('source'))
 if held.__globals__ is not g or held.__closure__:raise ValueError('Not the owned global block observer')
 old=held.__code__
 for field in ['co_code','co_consts','co_names','co_varnames','co_freevars','co_cellvars']:
  if getattr(old,field)!=getattr(original,field):raise ValueError('Held block observer differs from verified original')
 record=dict(plan_id=plan['plan_id'],checkpoint_instructions=g['kernel_instruction_estimate'],sampled_fields=['pc'],omitted_fields=['r0','lr'],old_host_bytecode_sha256=hashlib.sha256(old.co_code).hexdigest(),new_host_bytecode_sha256=hashlib.sha256(replacement.co_code).hexdigest(),scope='Host trace sampling only; native guest instructions, clock, watchdog, pause and IRQ logic retained')
 held.__code__=replacement;g['out']['compact_block_trace']=record
 return record
