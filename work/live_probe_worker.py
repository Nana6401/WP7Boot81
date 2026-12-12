"""Control an offline probe with durable CPU/RAM/device checkpoints."""
from pathlib import Path
import argparse,contextlib,hashlib,io,json,re,runpy,sys,time,traceback
from control_files import atomic_json,remove_with_retry
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'work/analysis-deps'))
from unicorn import UC_HOOK_BLOCK
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_CPSR
from live_kernel_runtime import resume_kernel,reload_stateless_adapters

def boot_namespace(source,args):
 from checkpoint_engine import enable_tracking
 enable_tracking()
 old=sys.argv;sys.argv=[str(source),*args]
 try:returned=runpy.run_path(str(source),run_name='__main__')
 finally:sys.argv=old
 if 'kernel_block' not in returned:raise RuntimeError('Kernel continuation hook was not installed')
 g=returned['kernel_block'].__globals__
 if g['u'] is not returned['u']:raise RuntimeError('Lost the original CPU namespace')
 return g

def report_basename(name):
 if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,150}\.json',name):raise ValueError('Report must be a plain JSON basename')
 return name

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--control-directory',required=True)
 parser.add_argument('--probe-source',default=str(ROOT/'work/probe_efi_entry.py'),help='Workspace work/ probe source; fixture override for native controls')
 parser.add_argument('--restore-checkpoint')
 parser.add_argument('--restored-report-name')
 parser.add_argument('--checkpoint-directory',default=str(ROOT/'outputs/checkpoints'))
 options,args=parser.parse_known_args()
 if args and args[0]=='--':args=args[1:]
 control=Path(options.control_directory).resolve()
 if (ROOT/'work').resolve() not in control.parents:raise ValueError('Control directory must be inside this workspace work directory')
 control.mkdir(parents=True,exist_ok=True);inbox=control/'inbox';responses=control/'responses';inbox.mkdir(exist_ok=True);responses.mkdir(exist_ok=True)
 state=dict(state='booting',last_report=None,scope='Offline in-memory continuation; no full boot or physical port inferred')
 def publish():
  atomic_json(control/'status.json',state)
 source=Path(options.probe_source).resolve()
 if (ROOT/'work').resolve() not in source.parents or source.suffix!='.py':raise ValueError('Probe source must be a workspace work Python file')
 publish()
 if options.restore_checkpoint:
  from checkpoint_codec import load_checkpoint
  g=load_checkpoint(options.restore_checkpoint)
  source=Path(g.get('__file__',source)).resolve()
  g['options'].report_name=options.restored_report_name or ('efi-restored-'+str(time.time_ns())+'.json')
 source_text=source.read_text()
 marker='hal_acpi_state=None\n'
 if marker not in source_text:raise RuntimeError('Probe report collector marker changed')
 collector=compile(source_text[source_text.index(marker):],str(source)+' [report collector]','exec')
 if not options.restore_checkpoint:g=boot_namespace(source,args)
 if not g['options'].instruction_clock:raise ValueError('Live continuation requires instruction-progress time; no host-time drift while halted')
 history=list(g.get('out',{}).get('live_continuation',{}).get('history',[])) if options.restore_checkpoint else []
 initial_report=report_basename(g['options'].report_name)
 state.update(state='idle',last_report=initial_report,estimated_kernel_instructions=g['kernel_instruction_estimate'],pc=hex(g['u'].reg_read(UC_ARM_REG_PC)),last_stop=g['out']['stop_reason']);publish()
 print('LIVE_READY '+json.dumps(state),flush=True)
 pause=control/'pause.request';poll_count=0
 if options.restore_checkpoint:
  pause.write_text('Restored from a durable checkpoint; explicit resume required')
  state['state']='paused'
 def check_pause():
  nonlocal poll_count
  poll_count+=1
  return poll_count%32==0 and pause.exists()
 if 'live_pause_checker' not in g:raise RuntimeError('Probe lacks the cooperative pause hook')
 g['live_pause_checker']=check_pause
 def save_report(name):
  name=report_basename(name);path=ROOT/'outputs/bootloader/analysis'/name
  if path.exists():raise ValueError('Refusing to overwrite an existing report')
  old=g['options'].report_name;g['options'].report_name=name
  try:
   # Run the original collector against the actual hook globals, not stale copies.
   # Suppress only its duplicate giant stdout JSON; the structured report is kept.
   with contextlib.redirect_stdout(io.StringIO()):exec(collector,g)
   g['out']['live_continuation']=dict(history=list(history),initial_report=initial_report,cpu_state_retained=True,clock_frozen_while_idle=True)
   atomic_json(path,g['out'])
  finally:g['options'].report_name=old
  state['last_report']=name
 def persist_checkpoint(reason):
  import checkpoint_codec,importlib
  save_checkpoint=importlib.reload(checkpoint_codec).save_checkpoint
  folder=Path(options.checkpoint_directory).resolve()
  if ROOT not in folder.parents:raise ValueError('Checkpoint folder must remain in workspace')
  name=f"checkpoint-{g['kernel_instruction_estimate']:012d}-{time.time_ns()}.wpckpt"
  result=save_checkpoint(g,folder/name);result['reason']=reason
  atomic_json(folder/'latest.json',result);atomic_json(control/'last-checkpoint.json',result)
  state['last_checkpoint']=result;state.pop('checkpoint_error',None);return result
 if options.restore_checkpoint:
  save_report(initial_report)
  state['last_checkpoint']=dict(path=str(Path(options.restore_checkpoint).resolve()),count=g['kernel_instruction_estimate'],reason='restored')
  publish()
 pause_saved_token=pause.stat().st_mtime_ns if options.restore_checkpoint else None
 while True:
  try:
   if pause.exists():
    state['state']='paused';token=pause.stat().st_mtime_ns
    if token!=pause_saved_token:
     pause_saved_token=token
     try:persist_checkpoint('pause')
     except Exception as error:state['checkpoint_error']=str(error);print('CHECKPOINT_ERROR '+traceback.format_exc(),flush=True)
     publish()
   pending=sorted(inbox.glob('*.json'))
   if not pending:time.sleep(0.2);continue
   command_file=pending[0];response_path=responses/command_file.name
   if response_path.exists():remove_with_retry(command_file);continue
   try:
    if command_file.stat().st_size>65536:raise ValueError('Oversized control command')
    command=json.loads(command_file.read_text());operation=command['operation']
    if operation=='close':
     state['state']='closed';publish();atomic_json(response_path,dict(ok=True,state='closed'));remove_with_retry(command_file);break
    if operation=='inspect':
     from arm_fault_diagnostics import describe_mapping
     address=int(command['address'],0) if isinstance(command['address'],str) else command['address']
     if not isinstance(address,int) or not 0<=address<1<<32:raise ValueError('Not an ARM32 address')
     result=describe_mapping(g['u'],address,bool(command.get('write')),command.get('size'))
    elif operation=='reload_adapters':
     names=reload_stateless_adapters(g)
     result={n:hashlib.sha256(Path(sys.modules[n].__file__).read_bytes()).hexdigest() for n in names}
     history.append(dict(operation=operation,module_sha256=result))
    elif operation=='resume':
     name=report_basename(command['report_name'])
     if (ROOT/'outputs/bootloader/analysis'/name).exists():raise ValueError('Refusing to overwrite an existing report')
     if pause.exists():raise ValueError('Pause request is present; remove it explicitly before resuming')
     state['state']='running';publish();result=resume_kernel(g,command['chunks']);history.append(dict(operation=operation,report_name=name,**result));save_report(name)
    elif operation=='snapshot':
     save_report(command['report_name']);result=dict(report_name=state['last_report'])
    elif operation=='checkpoint':
     result=persist_checkpoint('explicit')
    else:raise ValueError('Unknown live operation')
    atomic_json(response_path,dict(ok=True,result=result))
   except Exception as error:
    atomic_json(response_path,dict(ok=False,error=str(error),traceback=traceback.format_exc()))
   remove_with_retry(command_file)
   state.update(state='paused' if pause.exists() else 'idle',estimated_kernel_instructions=g['kernel_instruction_estimate'],pc=hex(g['u'].reg_read(UC_ARM_REG_PC)),last_stop=g['out']['stop_reason']);publish()
   print('LIVE_STATUS '+json.dumps(state),flush=True)
  except Exception as error:
   # Preserve the live CPU on control-file/diagnostic failures. Never boot or
   # auto-resume from here; leave an actionable host error and keep serving.
   detail=dict(error=str(error),traceback=traceback.format_exc(),estimated_kernel_instructions=g.get('kernel_instruction_estimate'),scope='Host control error; retained CPU was not reconstructed')
   print('LIVE_CONTROL_ERROR '+json.dumps(detail),flush=True);state.update(state='host_error',last_control_error=str(error))
   try:atomic_json(control/'last-control-error.json',detail);publish()
   except Exception:traceback.print_exc()
   time.sleep(.2)

if __name__=='__main__':main()
