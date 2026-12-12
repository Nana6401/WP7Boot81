"""Versioned compressed CPU/RAM/device checkpoints for this trusted workspace."""
import sys,os,io,json,time,zipfile,hashlib,ctypes as C,types,shutil,uuid,pickle,gc
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'work/analysis-deps'))
import cloudpickle,unicorn
from unicorn import Uc
from unicorn.arm_const import UC_ARM_REG_PC
from unicorn.unicorn_py3.unicorn import uclib
from checkpoint_engine import new_engine,restore_engine,save_engine
from control_files import replace_with_retry
FORMAT=1
FLOOR=8*1024**3
_READER=None
_CTYPES={}

def active_reader():
 if _READER is None:raise RuntimeError('No checkpoint restore in progress')
 return _READER
def sha_file(path):
 digest=hashlib.sha256()
 with Path(path).open('rb') as stream:
  for chunk in iter(lambda:stream.read(4*1024**2),b''):digest.update(chunk)
 return digest.hexdigest()
def restore_clock(values):
 from instruction_clock import InstructionClock
 clock=InstructionClock(values['hz'])
 for key,value in values.items():setattr(clock,key,value)
 return clock
def none_value():return None

def ctype_spec(cls):
 if cls is None:return None
 if isinstance(cls,type) and issubclass(cls,C._SimpleCData):return ('scalar',cls.__name__,getattr(cls,'_type_',None),C.sizeof(cls))
 if isinstance(cls,type) and issubclass(cls,C.Array):return ('array',ctype_spec(cls._type_),cls._length_)
 if isinstance(cls,type) and issubclass(cls,C._Pointer):return ('pointer',ctype_spec(cls._type_))
 if isinstance(cls,type) and issubclass(cls,(C.Structure,C.Union)):
  return ('union' if issubclass(cls,C.Union) else 'structure',cls.__name__,[(f[0],ctype_spec(f[1]),*f[2:]) for f in cls._fields_],getattr(cls,'_pack_',None),getattr(cls,'_anonymous_',()))
 if isinstance(cls,type) and issubclass(cls,C._CFuncPtr):return ('callback',[ctype_spec(t) for t in cls._argtypes_],ctype_spec(cls._restype_),cls._flags_)
 raise TypeError('Unsupported native type '+repr(cls))
def build_ctype(spec):
 if spec is None:return None
 key=json.dumps(spec,sort_keys=True)
 if key in _CTYPES:return _CTYPES[key]
 kind=spec[0]
 if kind=='scalar':
  result=getattr(C,spec[1]);assert result._type_==spec[2] and C.sizeof(result)==spec[3]
 elif kind=='array':result=build_ctype(spec[1])*spec[2]
 elif kind=='pointer':result=C.POINTER(build_ctype(spec[1]))
 elif kind in ('structure','union'):
  attrs={}
  if spec[3] is not None:attrs['_pack_']=spec[3]
  if spec[4]:attrs['_anonymous_']=tuple(spec[4])
  attrs['_fields_']=[(f[0],build_ctype(f[1]),*f[2:]) for f in spec[2]]
  result=type(spec[1],(C.Union if kind=='union' else C.Structure,),attrs)
 elif kind=='callback':
  flags=spec[3];factory=C.CFUNCTYPE if flags&1 else C.WINFUNCTYPE
  result=factory(build_ctype(spec[2]),*[build_ctype(t) for t in spec[1]],use_errno=bool(flags&8),use_last_error=bool(flags&16))
 else:raise ValueError('Unknown native type recipe')
 _CTYPES[key]=result;return result
def restore_cvalue(spec,data):
 cls=build_ctype(spec)
 if len(data)!=C.sizeof(cls):raise ValueError('Native value layout mismatch')
 return cls.from_buffer_copy(data)
def restore_library(path,functions):
 lib=C.CDLL(path)
 for name,argtypes,restype in functions:
  fn=getattr(lib,name);fn.argtypes=None if argtypes is None else [build_ctype(t) for t in argtypes];fn.restype=build_ctype(restype)
 return lib
def restore_library_function(path,name,argtypes,restype):return getattr(restore_library(path,[(name,argtypes,restype)]),name)
def restore_callback(spec,fn):return build_ctype(spec)(fn)
def callback_function(ptr):
 for obj in getattr(ptr,'_objects',{}).values():
  if type(obj).__name__=='CThunkObject':
   funcs=[r for r in gc.get_referents(obj) if isinstance(r,types.FunctionType)]
   if len(funcs)==1:return funcs[0]
 return None
def restore_file(path,position,size,digest):
 if Path(path).stat().st_size!=size or sha_file(path)!=digest:raise ValueError('Backing file changed: '+path)
 stream=open(path,'rb');stream.seek(position);return stream
def restore_ffu_reader(disk,position,closed):
 from ffu_disk import FfuReader
 reader=FfuReader(disk);reader.pos=position
 if closed:reader.close()
 return reader
def restore_pe(data):
 import pefile
 return pefile.PE(data=data)
def restore_capstone(arch,mode,detail,syntax,skipdata):
 from capstone import Cs
 cs=Cs(arch,mode);cs.detail=detail;cs.syntax=syntax;cs.skipdata=skipdata;return cs

class Writer:
 def __init__(self,archive,g):self.archive=archive;self.g=g;self.native=g.get('native_observer');self.memory=[];self.dependencies={};self.inputs={}
 def write_ram(self,u,start,size,permissions):
  name=f'ram/{len(self.memory):05d}.bin';digest=hashlib.sha256()
  with self.archive.open(name,'w',force_zip64=True) as stream:
   for offset in range(0,size,1024**2):
    if shutil.disk_usage(ROOT).free<FLOOR+8*1024**2:raise OSError('Checkpoint storage floor reached')
    data=bytes(u.mem_read(start+offset,min(1024**2,size-offset)));stream.write(data);digest.update(data)
  record=dict(entry=name,start=start,size=size,permissions=permissions,sha256=digest.hexdigest());self.memory.append(record);return record
 def dependency(self,path):
  path=Path(path).resolve()
  if path.is_file():self.dependencies[str(path)]=sha_file(path)

class StatePickler(cloudpickle.CloudPickler):
 def __init__(self,stream,writer):super().__init__(stream,protocol=5);self.writer=writer;self.globals_ref[id(writer.g)]=writer.g
 def reducer_override(self,obj):
  from instruction_clock import InstructionClock
  from native_block_observer import NativeObserver
  from ffu_disk import FfuReader
  import pefile
  from capstone import Cs
  if isinstance(obj,Uc):
   state=save_engine(obj,self.writer)
   return (new_engine,(obj._arch,obj._mode,obj.ctl_get_cpu_model()),state,None,None,restore_engine)
  if isinstance(obj,InstructionClock):return (restore_clock,({k:getattr(obj,k) for k in ['hz','ns','fraction','instructions','wait_advances']},))
  if isinstance(obj,NativeObserver):return (none_value,())
  if isinstance(obj,C.CDLL):
   path=str(obj._name);self.writer.dependency(path);functions=[]
   for name,value in vars(obj).items():
    if isinstance(value,C._CFuncPtr):functions.append((name,None if value.argtypes is None else [ctype_spec(t) for t in value.argtypes],ctype_spec(value.restype)))
   return (restore_library,(path,functions))
  if isinstance(obj,C._CFuncPtr):
   fn=callback_function(obj)
   if fn is not None:return (restore_callback,(ctype_spec(type(obj)),fn))
   lib=next((v for v in getattr(obj,'_objects',{}).values() if isinstance(v,C.CDLL)),None)
   if lib is None:raise TypeError('Unidentified native function pointer')
   self.writer.dependency(lib._name)
   return (restore_library_function,(str(lib._name),obj.__name__,None if obj.argtypes is None else [ctype_spec(t) for t in obj.argtypes],ctype_spec(obj.restype)))
  if isinstance(obj,type) and ((issubclass(obj,(C.Structure,C.Union)) and hasattr(obj,'_fields_')) or (issubclass(obj,(C.Array,C._Pointer,C._SimpleCData)) and hasattr(obj,'_type_')) or (issubclass(obj,C._CFuncPtr) and hasattr(obj,'_argtypes_'))):
   return (build_ctype,(ctype_spec(obj),))
  if isinstance(obj,(C.Structure,C.Union,C.Array,C._SimpleCData)):
   if isinstance(obj,(C.c_void_p,C.c_char_p,C.c_wchar_p)) and obj.value is not None:raise TypeError('Opaque native pointer cannot be checkpointed')
   return (restore_cvalue,(ctype_spec(type(obj)),C.string_at(C.byref(obj),C.sizeof(obj))))
  if isinstance(obj,C._Pointer):raise TypeError('Raw native pointer cannot be checkpointed')
  if isinstance(obj,FfuReader):
   path=str(obj.disk.path.resolve())
   if path not in self.writer.inputs:self.writer.inputs[path]=dict(size=Path(path).stat().st_size,sha256=sha_file(path))
   return (restore_ffu_reader,(obj.disk,obj.pos,obj.closed))
  if isinstance(obj,io.BufferedReader):
   if obj.closed:raise TypeError('Closed backing file is not resumable')
   path=str(Path(obj.name).resolve());digest=sha_file(path);size=Path(path).stat().st_size;self.writer.inputs[path]=dict(size=size,sha256=digest)
   return (restore_file,(path,obj.tell(),size,digest))
  if isinstance(obj,pefile.PE):return (restore_pe,(obj.write(),))
  if isinstance(obj,Cs):return (restore_capstone,(obj.arch,obj.mode,obj.detail,obj.syntax,obj.skipdata))
  return super().reducer_override(obj)

def engine_fingerprint():
 return dict(unicorn=unicorn.__version__,python=list(sys.version_info[:2]),bits=C.sizeof(C.c_void_p)*8,core_sha256=sha_file(uclib._name))

def architectural_state(u):
 from unicorn import arm_const as a
 names=[*[f'R{i}' for i in range(13)],'SP','LR','PC','CPSR','SPSR','FPEXC','FPSCR',*[f'D{i}' for i in range(32)]]
 registers={name:u.reg_read(getattr(a,'UC_ARM_REG_'+name)) for name in names}
 cp={}
 for name,crn,crm,op2 in [('SCTLR',1,0,0),('CPACR',1,0,2),('NSACR',1,1,2),('TTBR0',2,0,0),('TTBR1',2,0,1),('TTBCR',2,0,2),('DACR',3,0,0),('DFSR',5,0,0),('IFSR',5,0,1),('DFAR',6,0,0),('IFAR',6,0,2),('VBAR',12,0,0)]:cp[name]=u.cpr_read(15,0,crn,crm,op2,0,False)
 return dict(registers=registers,cp15=cp)

def device_fingerprints(g):
 from instruction_clock import InstructionClock
 def value(obj,seen):
  if obj is g:return '<root-namespace>'
  if obj is None or isinstance(obj,(str,int,float,bool)):return obj
  if isinstance(obj,InstructionClock):return {n:getattr(obj,n) for n in ['hz','ns','fraction','instructions','wait_advances']}
  if callable(obj):return '<callback>'
  if isinstance(obj,bytes):return obj.hex()
  if isinstance(obj,bytearray):return {'bytearray_hex':obj.hex()}
  if isinstance(obj,Path):return {'filesystem_path':str(obj)}
  if id(obj) in seen:return '<shared>'
  seen.add(id(obj))
  if isinstance(obj,dict):return {str(k):value(v,seen) for k,v in obj.items()}
  if isinstance(obj,(list,tuple)):return [value(v,seen) for v in obj]
  if isinstance(obj,set):return [value(v,seen) for v in sorted(obj)]
  if hasattr(obj,'__dict__'):return {k:value(v,seen) for k,v in vars(obj).items() if k not in ['g','u','hook','hooks','_native_header']}
  raise TypeError('Unrecognized device state '+str(type(obj)))
 result={}
 for name in ['instruction_clock','gic_model','qcom_timer_banks','counter','demand_ram','adm_config_model','cold_bam_models','rpm_model','mmcc_model','lcc_model','tsens_model','gcc_config_model','wfi_wait','device','shared_imem','usb_config','iommu_context','iommu_contexts','gsbi_config','cold_smem','slimbus_config','vfe_core','qup_controllers','sdcc_ports','prng_model','ssbi_virtual']:
  if name in g:
   data=json.dumps(value(g[name],set()),sort_keys=True).encode();result[name]=hashlib.sha256(data).hexdigest()
 return result

def export_cache(native):
 from native_block_observer import Layout,Entry
 cache=C.cast(native.pointer,C.POINTER(Layout)).contents.cache;result={}
 for index in range(1<<20):
  item=cache[index]
  if item.used:result[(int(item.pc),int(item.size),bool(item.thumb))]=int(item.count)
 if len(result)!=native.header.entries:raise ValueError('Native observer cache size mismatch')
 return result

def save_checkpoint(g,path):
 path=Path(path).resolve();path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():raise FileExistsError('Checkpoint already exists')
 u=g['u'];mapped=sum(b-a+1 for a,b,p in u.mem_regions())
 if shutil.disk_usage(path.parent).free<FLOOR+mapped+256*1024**2:raise OSError('Insufficient safe checkpoint storage headroom')
 native=g.get('native_observer');previous={k:g.get(k) for k in ['native_observer','kernel_tb_counts','live_pause_checker']}
 discarded={}
 # These are finished module-level FFU verification temporaries, not live
 # machine state. Refuse omission if a source-owned function still loads one.
 if Path(g.get('__file__','')).name=='probe_efi_entry.py' and g.get('firmware_exited'):
  import dis
  def uses(code,name):
   return any(i.opname in ('LOAD_GLOBAL','LOAD_NAME') and i.argval==name for i in dis.get_instructions(code)) or any(uses(c,name) for c in code.co_consts if isinstance(c,types.CodeType))
  functions=[v for v in g.values() if isinstance(v,types.FunctionType) and v.__globals__ is g]
  for name in ['digest','verified_source','block']:
   if name in g:
    if any(uses(f.__code__,name) for f in functions):raise ValueError('Startup temporary remains live: '+name)
    discarded[name]=g[name]
 if native is not None:native.sync(True)
 before=(g['kernel_instruction_estimate'],u.reg_read(UC_ARM_REG_PC),g['instruction_clock'].now())
 temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.partial')
 try:
  for name in discarded:g.pop(name)
  with zipfile.ZipFile(temporary,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as archive:
   writer=Writer(archive,g)
   if native is not None:g['kernel_tb_counts']=export_cache(native)
   g['native_observer']=None;g['live_pause_checker']=None
   writer.native=native
   buffer=io.BytesIO();StatePickler(buffer,writer).dump(g);data=buffer.getvalue();archive.writestr('state.pkl',data)
   for module in tuple(sys.modules.values()):
    name=getattr(module,'__file__',None)
    if name:
     f=Path(name).resolve()
     if (ROOT/'work') in f.parents and (ROOT/'work/analysis-deps') not in f.parents and f.suffix=='.py':writer.dependency(f)
   if g.get('__file__'):writer.dependency(g['__file__'])
   manifest=dict(format=FORMAT,fingerprint=engine_fingerprint(),state_sha256=hashlib.sha256(data).hexdigest(),memory=writer.memory,dependencies=writer.dependencies,inputs=writer.inputs,count=g['kernel_instruction_estimate'],pc=u.reg_read(UC_ARM_REG_PC),native_observer=native is not None,workspace=str(ROOT),session_kind='probe' if Path(g.get('__file__','')).name=='probe_efi_entry.py' else 'fixture',omitted_finished_startup_temporaries=list(discarded),cpu_reference=architectural_state(u),device_references=device_fingerprints(g))
   archive.writestr('manifest.json',json.dumps(manifest,indent=2))
  with temporary.open('rb+') as stream:os.fsync(stream.fileno())
  replace_with_retry(temporary,path)
 finally:
  for key,value in previous.items():g[key]=value
  g.update(discarded)
  if temporary.exists():temporary.unlink()
 assert before==(g['kernel_instruction_estimate'],u.reg_read(UC_ARM_REG_PC),g['instruction_clock'].now()),'Checkpoint export changed CPU/clock'
 saved=dict(path=str(path),bytes=path.stat().st_size,sha256=sha_file(path),count=g['kernel_instruction_estimate'])
 # Every save path, including the worker's automatic pause save, must carry
 # exact source dependencies before latest.json can select it. Previously
 # only the external continuation controller produced this companion file.
 baseline=path.with_suffix('.sources.zip');source_tmp=baseline.with_name(baseline.name+'.'+uuid.uuid4().hex+'.partial')
 try:
  with zipfile.ZipFile(source_tmp,'w',compression=zipfile.ZIP_DEFLATED) as sources:
   for name,digest in manifest['dependencies'].items():
    source=Path(name);data=source.read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:raise RuntimeError('Checkpoint source changed during archive: '+name)
    sources.writestr(source.relative_to(ROOT).as_posix(),data)
   sources.writestr('baseline-checkpoint.json',json.dumps(saved,indent=2))
  with source_tmp.open('rb+') as stream:os.fsync(stream.fileno())
  replace_with_retry(source_tmp,baseline)
 finally:
  if source_tmp.exists():source_tmp.unlink()
 return saved

def rebind_handles(root,mapping,engines):
 seen=set()
 def replacement(value):
  if isinstance(value,int):return mapping.get(value,value)
  if isinstance(value,list):value[:]=[mapping.get(v,v) if isinstance(v,int) else v for v in value];return value
  if isinstance(value,tuple):return tuple(mapping.get(v,v) if isinstance(v,int) else v for v in value)
  return value
 def walk(obj):
  if id(obj) in seen:return
  seen.add(id(obj))
  if isinstance(obj,(type,types.ModuleType,Uc,C.CDLL,C.Structure,C.Array,C._SimpleCData)):return
  if isinstance(obj,types.FunctionType):
   for name,cell in zip(obj.__code__.co_freevars,obj.__closure__ or ()):
    if name in ('handle','handles'):cell.cell_contents=replacement(cell.cell_contents)
    walk(cell.cell_contents)
  elif isinstance(obj,types.MethodType):walk(obj.__self__);walk(obj.__func__)
  elif isinstance(obj,dict):
   for value in obj.values():walk(value)
  elif isinstance(obj,(list,tuple,set)):
   for value in obj:walk(value)
  elif hasattr(obj,'__dict__'):
   for name,value in tuple(vars(obj).items()):
    if name in ('hook','hooks'):setattr(obj,name,replacement(value))
    walk(value)
 walk(root)
 for u in engines:
  for spec in getattr(u,'_checkpoint_hooks',{}).values():walk(spec[1]);walk(spec[2])
  for key,value in vars(u).items():
   if key in ('hook_add','_owned_retry_retirement'):walk(value)

def load_checkpoint(path,native=True):
 global _READER
 path=Path(path).resolve()
 with zipfile.ZipFile(path,'r') as archive:
  manifest=json.loads(archive.read('manifest.json'))
  if manifest['format']!=FORMAT or manifest['fingerprint']!=engine_fingerprint():raise ValueError('Checkpoint runtime fingerprint differs')
  for name,digest in manifest['dependencies'].items():
   if sha_file(name)!=digest:raise ValueError('Checkpoint dependency changed: '+name)
  for name,info in manifest['inputs'].items():
   if Path(name).stat().st_size!=info['size'] or sha_file(name)!=info['sha256']:raise ValueError('Checkpoint backing file changed: '+name)
  if sum(r['size'] for r in manifest['memory'])>2*1024**3:raise ValueError('Checkpoint exceeds RAM ceiling')
  data=archive.read('state.pkl')
  if hashlib.sha256(data).hexdigest()!=manifest['state_sha256']:raise ValueError('Checkpoint Python-state integrity mismatch')
  reader=types.SimpleNamespace(archive=archive,engines=[],handle_maps=[]);_READER=reader
  try:g=pickle.loads(data)
  finally:_READER=None
 mapping={}
 for part in reader.handle_maps:mapping.update(part)
 rebind_handles(g,mapping,reader.engines)
 if g['kernel_block'].__globals__ is not g:raise ValueError('Restored callback globals are not shared')
 from unicorn.arm_const import UC_ARM_REG_PC
 if g['kernel_instruction_estimate']!=manifest['count'] or g['u'].reg_read(UC_ARM_REG_PC)!=manifest['pc']:raise ValueError('Restored CPU checkpoint identity differs')
 g['live_pause_checker']=None;g['kernel_wall_started']=None
 if manifest['native_observer'] and native:
  from native_block_observer import install
  install(g,sha_file(ROOT/'work/native_block_observer.dll'),restore_stopped=bool(g.get('kernel_debug_events')))
 if architectural_state(g['u'])!=manifest['cpu_reference']:raise ValueError('Restored CPU/MMU/VFP registers differ')
 current=device_fingerprints(g)
 if current!=manifest['device_references']:raise ValueError('Restored device state differs: '+str([k for k in current if current[k]!=manifest['device_references'].get(k)]))
 g['out']['checkpoint_restore']=dict(path=str(path),count=manifest['count'],fresh_process=True,starts_paused=True)
 return g
