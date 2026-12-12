"""Offline donor EFI probe with explicitly scoped synthetic firmware services.
Optional donor storage is file-backed and read-only. Unimplemented services stop
execution; this is not a Lumia hardware emulator or flashable firmware.
"""
from pathlib import Path
import sys,struct,json,zlib,uuid,argparse,ctypes,time,datetime,re,collections,secrets,hashlib
root=next(parent for parent in Path(__file__).resolve().parents if (parent/'work/analysis-deps').is_dir() and (parent/'outputs').is_dir())
sys.path.insert(0,str(root/'work/analysis-deps'))
from unicorn import *
from unicorn.arm_const import *
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM,CS_MODE_THUMB
parser=argparse.ArgumentParser()
parser.add_argument('--native-block-observer',action='store_true',help='Tested host-native observation only; requires explicit virtual donor platform')
parser.add_argument('--donor-virtual-platform',action='store_true',help='Cold-start explicitly synthetic donor configuration peripherals; reserve GCC before EFI allocation; no physical port claim')
parser.add_argument('--max-native-faults',type=int,default=64,help='Bound proven guest translation-fault delivery (1..4096)')
parser.add_argument('--single-cpu-acpi',action='store_true',help='Publish one enabled boot CPU in donor MADT and GIC capabilities; no fake AP startup')
parser.add_argument('--emulate-debug-notifications',action='store_true',help='Consume only verified DebugService2 symbol load/unload notifications with no host debugger; all other debugger traps stop')
parser.add_argument('--deliver-translation-aborts',action='store_true',help='Deliver proven Thumb instruction/data translation faults through native guest abort vectors; unknown or other fault types stop')
parser.add_argument('--demand-ram-backing',action='store_true',help='Back only declared ordinary RAM on data-access faults after firmware exit; no MMIO/protection bypass')
parser.add_argument('--stop-after-clock-init',action='store_true',help='Stop after original HAL clock initialization returns success; requires explicit timer IRQ delivery')
parser.add_argument('--deliver-timer-irqs',action='store_true',help='Route modeled CPU0 GPT/DGT matches through GIC acknowledgement and ARM IRQ vectors; bounded single-CPU experiment')
parser.add_argument('--emulate-qcom-timers',action='store_true',help='Reserve donor Qualcomm timer MMIO and model GPT/DGT counting; no IRQ delivery or Lumia 800 compatibility claim')
parser.add_argument('--trace-hal-timers',action='store_true',help='Capture bounded donor HAL timer descriptors and callback results')
parser.add_argument('--emulate-cycle-counter',action='store_true',help='Model the frozen donor HAL cycle counter using a host-monotonic 5 MHz clock; not physical phone timing')
parser.add_argument('--emulate-yield-hint',action='store_true',help='Handle verified donor HAL/kernel Thumb YIELD hints as no-ops in the single-vCPU emulator')
parser.add_argument('--donor-acpi',action='store_true',help='Install donor Lumia 520 ACPI in the offline firmware handoff; not Lumia 800 hardware tables')
parser.add_argument('--instruction-clock',action='store_true',help='Use declared instruction-progress virtual time with bounded advancement in known HAL delay loops; not physical timing')
parser.add_argument('--direct-ffu',action='store_true',help='Read donor disk directly from verified retained FFU without a materialized disk image')
parser.add_argument('--phone-derived-map',action='store_true',help='Use the explicitly labeled phone-derived emulation map')
parser.add_argument('--console-input',action='store_true',help='Enable the partial software-only console-input adapter')
parser.add_argument('--donor-storage',action='store_true',help='Expose donor EFIESP GPT device path (offline only)')
parser.add_argument('--whole-donor-disk',action='store_true',help='Expose read-only parent donor disk and parented partition paths')
parser.add_argument('--donor-disk',action='store_true',help='Expose donor GPT partitions as read-only emulated block devices')
parser.add_argument('--emulated-nvram',action='store_true',help='Use separate PC-only persistent firmware-variable store')
parser.add_argument('--host-rng',action='store_true',help='Expose a host OS randomness backend for offline emulation only')
parser.add_argument('--experiment-no-hw-debug',action='store_true',help='Offline only: guest-RAM fallback sets per-CPU hardware breakpoint/watchpoint counts to zero')
parser.add_argument('--experiment-local-tlbi',action='store_true',help='Offline single-vCPU experiment: execute verified broadcast TLBI sites through corresponding local CP15 operations')
parser.add_argument('--firmware-vfp-access',action='store_true',help='Model firmware NSACR CP10/CP11 access permission; no feature ID spoof')
parser.add_argument('--cpu-model',choices=['cortex-a8','cortex-a9','cortex-a15'],default='cortex-a8',help='Explicit emulator CPU control; none is a Lumia Scorpion model')
parser.add_argument('--experiment-skip-cpu-gates',action='store_true',help='Offline only: bypass five verified donor CPU-feature conditional branches; missing CPU semantics are NOT supplied')
parser.add_argument('--max-timer-irqs',type=int,default=1024,help='Bound IRQ entries in extended runs (1..16384)')
parser.add_argument('--kernel-time-limit',type=int,default=90,help='Kernel-stage wall-time safety limit in seconds (1..600)')
parser.add_argument('--kernel-chunks',type=int,default=1,help='Continue bounded kernel execution chunks in the same CPU state, stopping on the first error')
parser.add_argument('--kernel-instructions',type=int,default=0,help='Run a bounded offline kernel probe after validated entry')
parser.add_argument('--exit-boot-services',action='store_true',help='Enable validated offline firmware shutdown and kernel-entry stop')
parser.add_argument('--report-name',help='Separate JSON report filename (no directory)')
parser.add_argument('--trace-device',action='store_true',help='Trace physical and virtual winload initialization checkpoints')
parser.add_argument('--no-report',action='store_true',help='Do not replace probe reports when initializing adapter tests')
parser.add_argument('--ram-uncached',action='store_true',help='Advertise UC and WB capabilities for modeled usable RAM')
parser.add_argument('--trace-blocks',action='store_true',help='Enable costly bounded winload block tracing')
parser.add_argument('--trace-winload',action='store_true',help='Trace fixed-base donor winload and stop at return')
parser.add_argument('--firmware-mmu',action='store_true',help='Initialize ARMv7 4 KiB firmware identity mappings')
parser.add_argument('--trace-mobile',action='store_true',help='Keep bounded mobile-startup basic-block trace')
parser.add_argument('--instruction-chunks',type=int,default=1,help='Continue up to N bounded instruction chunks without resetting guest state')
parser.add_argument('--instruction-budget',type=int,default=50000000)
options=parser.parse_args()
if options.report_name and (Path(options.report_name).name!=options.report_name or not options.report_name.endswith('.json')):parser.error('Invalid report name')
if not 1<=options.instruction_chunks<=8:parser.error('Instruction chunks must be 1..8')
if not 1<=options.instruction_budget<=1000000000:parser.error('Instruction budget must be 1..1000000000')
if options.instruction_clock and not (options.emulate_qcom_timers and options.emulate_cycle_counter):parser.error('Instruction clock requires both modeled timer sources')
if options.donor_virtual_platform and not (options.phone_derived_map and options.instruction_clock and options.single_cpu_acpi and options.kernel_instructions):parser.error('Virtual donor profile requires managed map, shared clock, single-CPU donor ACPI and kernel probe')
if options.native_block_observer and not options.donor_virtual_platform:parser.error('Native observation requires the explicit virtual donor profile')
if options.demand_ram_backing and not options.phone_derived_map:parser.error('Demand RAM requires the explicit memory model')
if options.stop_after_clock_init and not options.deliver_timer_irqs:parser.error('Clock milestone requires timer IRQ delivery')
if options.deliver_timer_irqs and not options.emulate_qcom_timers:parser.error('Timer IRQ delivery requires the explicit donor timer model')
if options.emulate_qcom_timers and not (options.donor_acpi and options.firmware_mmu and options.emulate_yield_hint):parser.error('Qualcomm timer model requires donor ACPI and firmware MMU')
if options.emulate_cycle_counter and not options.emulate_yield_hint:parser.error('Counter modeling requires the bounded HAL hint experiment')
if options.emulate_yield_hint and (not options.kernel_instructions or not options.report_name):parser.error('YIELD emulation requires a separately reported bounded kernel run')
if options.donor_acpi and not options.phone_derived_map:parser.error('Donor ACPI requires managed firmware memory')
if options.single_cpu_acpi and not (options.donor_acpi and options.emulate_qcom_timers):parser.error('Single CPU profile requires donor ACPI and matching GIC model')
if options.firmware_mmu and not options.phone_derived_map:parser.error('--firmware-mmu requires --phone-derived-map')
if not 1<=options.kernel_chunks<=128:parser.error('Kernel chunks must be 1..128')
if not 1<=options.max_timer_irqs<=16384:parser.error('IRQ bound must be 1..16384')
if not 1<=options.max_native_faults<=16384:parser.error('Native fault bound must be 1..16384')
if not 1<=options.kernel_time_limit<=600:parser.error('Kernel time bound must be 1..600')
if options.kernel_chunks>1 and not options.kernel_instructions:parser.error('Kernel chunks require a kernel instruction budget')
if not 0<=options.kernel_instructions<=1000000:parser.error('Kernel probe must be 0..1000000 instructions')
if options.experiment_no_hw_debug and not options.experiment_skip_cpu_gates:parser.error('Debug fallback requires the separately labeled CPU experiment')
if options.experiment_local_tlbi and not options.experiment_skip_cpu_gates:parser.error('Local TLBI experiment requires the separately labeled CPU gate experiment')
if options.experiment_skip_cpu_gates and (not options.kernel_instructions or not options.report_name):parser.error('CPU experiment requires bounded kernel execution and a separate report name')
if options.kernel_instructions and not options.exit_boot_services:parser.error('--kernel-instructions requires --exit-boot-services')
if options.exit_boot_services and not (options.phone_derived_map and options.firmware_mmu):parser.error('--exit-boot-services requires modeled memory and MMU')
if options.whole_donor_disk and not (options.donor_disk and options.donor_storage):parser.error('--whole-donor-disk requires --donor-storage --donor-disk')
nvram_file=root/'work/emulated-nvram.json'
nvram=json.loads(nvram_file.read_text()) if options.emulated_nvram and nvram_file.exists() else {}
if options.emulated_nvram:
    # Explicit model default: this emulator provides no offline crash-dump facility.
    nvram.setdefault('77fa9abd-0359-4d32-bd60-28f4e78f784b:OfflineMemoryDumpUseCapability',dict(attributes=7,data='00'))
input_library=None
if options.console_input:
    class InputKey(ctypes.Structure):_fields_=[('scan',ctypes.c_uint16),('char',ctypes.c_uint16)]
    class KeyData(ctypes.Structure):_fields_=[('key',InputKey),('shift',ctypes.c_uint32),('toggle',ctypes.c_uint8),('pad',ctypes.c_uint8*3)]
    class InputQueue(ctypes.Structure):_fields_=[('head',ctypes.c_uint32),('count',ctypes.c_uint32),('toggle',ctypes.c_uint32),('keys',KeyData*16)]
    input_state=InputQueue()
    input_library=ctypes.CDLL(str(root/'work/input_host.dll'))
    for method,types in [('reset',[ctypes.POINTER(InputQueue)]),('read_ex',[ctypes.POINTER(InputQueue),ctypes.POINTER(KeyData)]),
                         ('read_basic',[ctypes.POINTER(InputQueue),ctypes.POINTER(InputKey)]),('set_state',[ctypes.POINTER(InputQueue),ctypes.c_uint8])]:
        getattr(input_library,method).argtypes=types;getattr(input_library,method).restype=ctypes.c_uint32
    assert input_library.reset(ctypes.byref(input_state))==0
map_library=None
if options.phone_derived_map:
    U=ctypes.c_uint32
    class Descriptor(ctypes.Structure):
        _fields_=[('type',U),('pad',U)]+[(n,ctypes.c_uint64) for n in ['physical_start','virtual_start','pages','attributes']]
    class MemoryMap(ctypes.Structure):
        _fields_=[('descriptors',Descriptor*128),('count',U),('key',U),('exited',U)]
    model=json.loads((root/'outputs/bootloader/analysis/phone-derived-efi-map.json').read_text())
    if options.ram_uncached:
        for d in model['descriptors']:
            if 1<=d['type']<=7:d['attributes']|=1
    if options.exit_boot_services:
        runtime_descriptors=[]
        for d in model['descriptors']:
            if d['physical_start']==0x03000000 and d['pages']==512:
                for first,pages,kind in [(0x03000000,16,6),(0x03010000,1,5),(0x03011000,495,6)]:
                    item=dict(d);item.update(physical_start=first,pages=pages,type=kind,attributes=d['attributes']|0x8000000000000000)
                    runtime_descriptors.append(item)
            else:runtime_descriptors.append(d)
        model['descriptors']=runtime_descriptors
    if options.emulate_qcom_timers:
        from qcom_timer_model import reserve_timer_page
        for mmio_page in [0x02000000,0x02002000,0x0200a000,0x0208a000,0x0209a000]:model['descriptors']=reserve_timer_page(model['descriptors'],mmio_page)
    if options.donor_virtual_platform:
        from donor_virtual_platform import reserve_gcc
        model['descriptors']=reserve_gcc(model['descriptors'])
    entries=(Descriptor*len(model['descriptors']))(*[Descriptor(d['type'],0,d['physical_start'],0,d['pages'],d['attributes']) for d in model['descriptors']])
    map_state=MemoryMap()
    map_library=ctypes.CDLL(str(root/'work/memory_host.dll'))
    map_library.map_init.argtypes=[ctypes.POINTER(MemoryMap),ctypes.POINTER(Descriptor),U]
    map_library.map_init.restype=U
    map_library.get_map.argtypes=[ctypes.POINTER(MemoryMap),ctypes.POINTER(U),ctypes.c_void_p,ctypes.POINTER(U),ctypes.POINTER(U),ctypes.POINTER(U)]
    map_library.get_map.restype=U
    map_library.allocate_pages.argtypes=[ctypes.POINTER(MemoryMap),U,U,U,ctypes.POINTER(ctypes.c_uint64)]
    map_library.allocate_pages.restype=U
    map_library.release_pages.argtypes=[ctypes.POINTER(MemoryMap),ctypes.c_uint64,U]
    map_library.release_pages.restype=U
    map_library.exit_map.argtypes=[ctypes.POINTER(MemoryMap),U]
    map_library.exit_map.restype=U
    assert map_library.map_init(ctypes.byref(map_state),entries,len(entries))==0

base=0x01000000;entry=base+0x11511
u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
u.ctl_set_cpu_model({'cortex-a8':UC_CPU_ARM_CORTEX_A8,'cortex-a9':UC_CPU_ARM_CORTEX_A9,'cortex-a15':UC_CPU_ARM_CORTEX_A15}[options.cpu_model])
if options.firmware_vfp_access:
    u.cpr_write(15,0,1,1,2,0,False,u.cpr_read(15,0,1,1,2,0,False)|0xc00) # NSACR CP10/CP11 access
image=(root/'work/bootarm-mapped.bin').read_bytes()
u.mem_map(base,(len(image)+4095)&~4095);u.mem_write(base,image)
ram=0x03000000
u.mem_map(ram,0x200000)
instruction_clock=None
if options.instruction_clock:
    from instruction_clock import InstructionClock
    instruction_clock=InstructionClock()
gic_model=None
gic_accesses=[]
if options.emulate_qcom_timers:
    from gicv2_model import GicV2
    gic_model=GicV2(cpu_interfaces=1 if options.single_cpu_acpi else 2)
    for mmio_page in [GicV2.DIST,GicV2.CPU]:u.mem_map(mmio_page,4096)
    def gic_access(uc,access,address,size,value,data):
        global stop_reason_override
        try:
            if access==UC_MEM_READ:
                result=gic_model.access(address,size)
                uc.mem_write(address,int(result).to_bytes(size,'little'))
            else:gic_model.access(address,size,True,value);result=value
            if len(gic_accesses)<128:gic_accesses.append(dict(operation='read' if access==UC_MEM_READ else 'write',physical=hex(address),value=hex(result)))
        except ValueError as error:
            stop_reason_override='Unsupported GIC register model operation: '+str(error)
            gic_accesses.append(dict(error=str(error),physical=hex(address)))
            uc.emu_stop()
    for mmio_page in [GicV2.DIST,GicV2.CPU]:u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,gic_access,begin=mmio_page,end=mmio_page+4095)
qcom_timer_bank=None
qcom_timer_banks={}
qcom_timer_accesses=[]
if options.emulate_qcom_timers:
    from qcom_timer_model import QcomTimerBank,create_timer_banks
    timer_clock=instruction_clock.now if instruction_clock else time.perf_counter_ns
    qcom_timer_banks=create_timer_banks(timer_clock)
    qcom_timer_bank=qcom_timer_banks[QcomTimerBank.BASE]
    for bank_base in qcom_timer_banks:u.mem_map(bank_base,4096)
    def qcom_timer_access(uc,access,address,size,value,data):
        global stop_reason_override
        bank=qcom_timer_banks[address&~4095]
        offset=address&4095
        try:
            if size!=4 or offset&3:raise ValueError('Only aligned u32 timer accesses are modeled')
            if access==UC_MEM_READ:
                result=bank.read32(offset)
                uc.mem_write(address,struct.pack('<I',result))
            else:
                bank.write32(offset,value);result=value
                if options.deliver_timer_irqs and address&~4095==0x0208a000:
                    gic_model.set_line(17,bank.dgt.irq_pending and bool(bank.dgt.enable&1))
                    gic_model.set_line(18,bank.gpt.irq_pending and bool(bank.gpt.enable&1))
            if len(qcom_timer_accesses)<64:qcom_timer_accesses.append(dict(pc=hex(uc.reg_read(UC_ARM_REG_PC)),operation='read' if access==UC_MEM_READ else 'write',physical=hex(address),offset=hex(offset),value=hex(result)))
        except ValueError as error:
            stop_reason_override='Unsupported Qualcomm timer MMIO: '+str(error)
            qcom_timer_accesses.append(dict(error=str(error),pc=hex(uc.reg_read(UC_ARM_REG_PC)),offset=hex(offset)))
            uc.emu_stop()
    for bank_base in qcom_timer_banks:u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,qcom_timer_access,begin=bank_base,end=bank_base+4095)
if options.donor_virtual_platform:
    from donor_virtual_platform import install
    install(globals())
mmu_setup=None
if options.firmware_mmu:
    from armv7_mmu import build_identity,install_cpu
    table_base=0x03300000
    # Translate only modeled RAM banks; mapped translation != allocated backing RAM.
    ranges=[(int(bank['start'],16),bank['bytes']) for bank in model['measured_banks']]
    tables,mmu_setup=build_identity(ranges,table_base)
    if options.emulate_qcom_timers:
        tables=bytearray(tables)
        device_pages=[0x02000000,0x02002000,0x0200a000,0x0208a000,0x0209a000]
        if options.donor_virtual_platform:device_pages+=list(range(0x900000,0x904000,4096))
        for timer in device_pages:
            coarse=struct.unpack_from('<I',tables,(timer>>20)*4)[0]&~0x3ff
            struct.pack_into('<I',tables,coarse-table_base+((timer>>12)&255)*4,timer|0x437)
        tables=bytes(tables);mmu_setup['device_page_control']=dict(physical_pages=[hex(x) for x in device_pages],pte='0x437',scope='Shareable Device/XN donor MMIO pages in emulator only')

    allocated=ctypes.c_uint64(table_base)
    status=map_library.allocate_pages(ctypes.byref(map_state),2,6 if options.exit_boot_services else 4,len(tables)//4096,ctypes.byref(allocated))
    if status!=0:raise RuntimeError('Cannot reserve emulator page-table storage: '+hex(status))
    u.mem_map(table_base,len(tables));u.mem_write(table_base,tables)
    mmu_setup['initial_sctlr']=hex(install_cpu(u,table_base))
    mmu_setup['ownership']='RuntimeServicesData reservation in emulator only' if options.exit_boot_services else 'Additional BootServicesData reservation in emulator only'
system=ram+0x1000;boot=ram+0x2000;runtime=ram+0x3000
console=ram+0x4000;input_console=ram+0x5000
traps=ram+0x10000;handle=ram+0x100;stack=ram+0x1f0000
services={};requests=[];faults=[];stop_reason_override=None
def put(address,value):u.mem_write(address,struct.pack('<I',value))
def trap(name):
    address=traps+len(services)*4
    services[address]=name
    u.mem_write(address,b'\x70\x00\x20\xe1') # ARM BKPT; hook stops before it.
    return address
def header(address,signature,size):
    table=bytearray(u.mem_read(address,size))
    struct.pack_into('<QIIII',table,0,signature,0x2001f,size,0,0)
    struct.pack_into('<I',table,16,zlib.crc32(table)&0xffffffff)
    u.mem_write(address,bytes(table))
boot_names='RaiseTPL RestoreTPL AllocatePages FreePages GetMemoryMap AllocatePool FreePool CreateEvent SetTimer WaitForEvent SignalEvent CloseEvent CheckEvent InstallProtocolInterface ReinstallProtocolInterface UninstallProtocolInterface HandleProtocol Reserved RegisterProtocolNotify LocateHandle LocateDevicePath InstallConfigurationTable LoadImage StartImage Exit UnloadImage ExitBootServices GetNextMonotonicCount Stall SetWatchdogTimer ConnectController DisconnectController OpenProtocol CloseProtocol OpenProtocolInformation ProtocolsPerHandle LocateHandleBuffer LocateProtocol InstallMultipleProtocolInterfaces UninstallMultipleProtocolInterfaces CalculateCrc32 CopyMem SetMem CreateEventEx'.split()
runtime_names='GetTime SetTime GetWakeupTime SetWakeupTime SetVirtualAddressMap ConvertPointer GetVariable GetNextVariableName SetVariable GetNextHighMonotonicCount ResetSystem UpdateCapsule QueryCapsuleCapabilities QueryVariableInfo'.split()
for index,name in enumerate(boot_names):put(boot+24+index*4,trap('BootServices.'+name) if name!='Reserved' else 0)
for index,name in enumerate(runtime_names):put(runtime+24+index*4,trap('RuntimeServices.'+name))
for index,name in enumerate('Reset OutputString TestString QueryMode SetMode SetAttribute ClearScreen SetCursorPosition EnableCursor'.split()):put(console+index*4,trap('ConsoleOut.'+name))
put(input_console,trap('ConsoleIn.Reset'));put(input_console+4,trap('ConsoleIn.ReadKeyStroke'))
input_ex=ram+0x8400;input_event=ram+0x8500
if options.console_input:
    for offset,name in [(0,'Reset'),(4,'ReadKeyStrokeEx'),(12,'SetState'),(16,'RegisterKeyNotify'),(20,'UnregisterKeyNotify')]:
        put(input_ex+offset,trap('ConsoleInEx.'+name))
    put(input_ex+8,input_event);put(input_console+8,input_event)
for offset,value in [(24,ram+0x6000),(28,1),(32,ram+0x6100),(36,input_console),
                     (40,ram+0x6200),(44,console),(48,ram+0x6300),(52,console),
                     (56,runtime),(60,boot),(64,0),(68,0)]:put(system+offset,value)
u.mem_write(ram+0x6000,'WPBoot service probe\0'.encode('utf-16-le'))
header(boot,0x56524553544f4f42,200)
header(runtime,0x56524553544e5552,80)
acpi_configuration=None
if options.donor_acpi:
    from donor_acpi import build_donor_acpi
    acpi_bytes,facs_bytes,acpi_configuration=build_donor_acpi(root/'outputs/extracted/lumia520-plat/ACPI',single_cpu=options.single_cpu_acpi)
    for start,payload,kind in [(0x03200000,acpi_bytes,9),(0x03220000,facs_bytes+bytes(4096-len(facs_bytes)),10)]:
        allocated=ctypes.c_uint64(start)
        status=map_library.allocate_pages(ctypes.byref(map_state),2,kind,len(payload)//4096,ctypes.byref(allocated))
        assert status==0,'Cannot reserve ACPI firmware memory'
        u.mem_map(start,len(payload));u.mem_write(start,payload)
    config=ram+0xe000
    u.mem_write(config,uuid.UUID('8868e871-e4f1-11d3-bc22-0080c73c8881').bytes_le+struct.pack('<I',0x03200000))
    put(system+64,1);put(system+68,config)
header(system,0x5453595320494249,72)
put(console+36,ram+0x6400) # valid mode-structure storage, initially zero
text_columns=80;text_rows=25;text_grid=[[' ']*text_columns for _ in range(text_rows)]
text_state=dict(column=0,row=0,attribute=7,visible=False)
console_output=[]
def sync_console():
    for offset,value in [(0,1),(4,0),(8,text_state['attribute']),(12,text_state['column']),(16,text_state['row'])]:put(ram+0x6400+offset,value)
    u.mem_write(ram+0x6400+20,bytes([int(text_state['visible']),0,0,0]))
def clear_console():
    text_grid[:]=[[' ']*text_columns for _ in range(text_rows)]
    text_state['column']=0;text_state['row']=0;sync_console()
def read_text(pointer):
    if not pointer:return None
    chars=[]
    for i in range(4096):
        value=struct.unpack('<H',u.mem_read(pointer+2*i,2))[0]
        if value==0:return ''.join(chars)
        chars.append(chr(value))
    return None
if options.console_input:sync_console()
loaded=ram+0x8000
device_handle=ram+0x8100
device_path=ram+0x8200
name='\\EFI\\Boot\\bootarm.efi\0'.encode('utf-16-le')
u.mem_write(device_path,struct.pack('<BBH',4,4,4+len(name))+name+b'\x7f\xff\x04\0')
for offset,value in [(0,0x1000),(4,0),(8,system),(12,device_handle),(16,device_path),
                     (20,0),(24,0),(28,0),(32,base),(48,1),(52,2),(56,0)]:put(loaded+offset,value)
u.mem_write(loaded+40,struct.pack('<Q',len(image)))
device_root_path=ram+0x8300
u.mem_write(device_root_path,b'\x7f\xff\x04\0') # synthetic root for metadata-only probing
storage_parent_path=b''
if options.whole_donor_disk:
    storage_parent_path=struct.pack('<BBH',1,4,20)+uuid.uuid5(uuid.NAMESPACE_URL,'urn:wpboot:offline:donor-disk-controller').bytes_le
if options.donor_storage:
    # UEFI packed HARDDRIVE_DEVICE_PATH; values read from donor GPT.
    if options.direct_ffu:
        from ffu_disk import FfuDisk
        manifest=json.loads((root/'outputs/firmware-backups/manifest.json').read_text())
        source_entry=next(x for x in manifest if x['Backup'].lower().endswith('.ffu'))
        source_path=root/'outputs/firmware-backups'/Path(source_entry['Backup']).name
        digest=hashlib.sha256()
        with source_path.open('rb') as verified_source:
            for block in iter(lambda:verified_source.read(8*1024*1024),b''):digest.update(block)
        assert digest.hexdigest().lower()==source_entry['SHA256'].lower(),'Donor FFU backup hash mismatch'
        disk=FfuDisk(source_path);disk.info['source_sha256']=digest.hexdigest()
    else:disk=root/'work/python/lumia520.img'
    with disk.open('rb') as source:
        source.seek(512);gpt=source.read(512)
        assert gpt[:8]==b'EFI PART'
        table_lba=struct.unpack_from('<Q',gpt,72)[0]
        entry_size=struct.unpack_from('<I',gpt,84)[0]
        source.seek(table_lba*512+20*entry_size);partition=source.read(entry_size)
    start,end=struct.unpack_from('<QQ',partition,32)
    assert partition[56:128].decode('utf-16-le').rstrip('\0')=='EFIESP'
    u.mem_write(device_root_path,storage_parent_path+struct.pack('<BBHIQQ',4,1,42,21,start,end-start+1)+partition[16:32]+bytes([2,2])+b'\x7f\xff\x04\0')
protocol_registry={
    (handle,'5b1b31a1-9562-11d2-8e3f-00a0c969723b'):loaded,
    (device_handle,'09576e91-6d3f-11d2-8e39-00a0c969723b'):device_root_path,
}
if options.console_input:
    protocol_registry.update({
        (ram+0x6100,'dd9e7534-7762-4698-8c14-f58517a625aa'):input_ex,
        (ram+0x6100,'387477c1-69c7-11d2-8e39-00a0c969723b'):input_console,
    })
block_devices={}
if options.donor_storage:
    block_io=ram+0x8600;block_media=ram+0x8700
    storage_file=(root/'work/lumia520-partitions/20.EFIESP.fat').open('rb')
    storage_size=storage_file.seek(0,2);storage_file.seek(0)
    assert storage_size==(end-start+1)*512
    u.mem_write(block_io,struct.pack('<Q',0x10000))
    put(block_io+8,block_media)
    for offset,method in [(12,'Reset'),(16,'ReadBlocks'),(20,'WriteBlocks'),(24,'FlushBlocks')]:
        put(block_io+offset,trap('BlockIO.'+method))
    media=bytearray(32)
    struct.pack_into('<I5B',media,0,1,0,1,1,1,0)
    struct.pack_into('<II',media,12,512,1)
    struct.pack_into('<Q',media,24,storage_size//512-1)
    u.mem_write(block_media,bytes(media))
    protocol_registry[(device_handle,'964e5b21-6459-11d2-8e39-00a0c969723b')]=block_io
    block_devices[block_io]=(storage_file,0,storage_size)
    if options.donor_disk:
        donor_file=disk.open('rb')
        partition_count=struct.unpack_from('<I',gpt,80)[0]
        assert partition_count<=128 and 128<=entry_size<=4096
        for index in range(partition_count):
            if index==20:continue
            donor_file.seek(table_lba*512+index*entry_size);part=donor_file.read(entry_size)
            if part[:16]==bytes(16):continue
            first,last=struct.unpack_from('<QQ',part,32)
            assert first<=last and (last+1)*512<=disk.stat().st_size
            slot=ram+0x9000+index*256
            part_handle=slot;part_path=slot+4;part_io=slot+80;part_media=slot+112
            u.mem_write(part_path,storage_parent_path+struct.pack('<BBHIQQ',4,1,42,index+1,first,last-first+1)+part[16:32]+bytes([2,2])+b'\x7f\xff\x04\0')
            u.mem_write(part_io,bytes(u.mem_read(block_io,32)));put(part_io+8,part_media)
            u.mem_write(part_media,bytes(u.mem_read(block_media,32)));u.mem_write(part_media+24,struct.pack('<Q',last-first))
            protocol_registry[(part_handle,'09576e91-6d3f-11d2-8e39-00a0c969723b')]=part_path
            protocol_registry[(part_handle,'964e5b21-6459-11d2-8e39-00a0c969723b')]=part_io
            block_devices[part_io]=(donor_file,first*512,(last-first+1)*512)
        if options.whole_donor_disk:
            whole_io=ram+0x8a00;whole_media=ram+0x8a40;whole_handle=ram+0x8b00;whole_path=ram+0x8b10
            u.mem_write(whole_path,storage_parent_path+b'\x7f\xff\x04\0')
            u.mem_write(whole_io,bytes(u.mem_read(block_io,32)));put(whole_io+8,whole_media)
            u.mem_write(whole_media,bytes(u.mem_read(block_media,32)))
            u.mem_write(whole_media+6,b'\0') # LogicalPartition = FALSE
            u.mem_write(whole_media+24,struct.pack('<Q',disk.stat().st_size//512-1))
            protocol_registry[(whole_handle,'09576e91-6d3f-11d2-8e39-00a0c969723b')]=whole_path
            protocol_registry[(whole_handle,'964e5b21-6459-11d2-8e39-00a0c969723b')]=whole_io
            block_devices[whole_io]=(donor_file,0,disk.stat().st_size)


if options.host_rng:
    rng_protocol=ram+0x8800;rng_handle=ram+0x8900
    host_rng_algorithm=uuid.uuid5(uuid.NAMESPACE_URL,'urn:wpboot:offline:host-os-randomness').bytes_le
    put(rng_protocol,trap('RNG.GetInfo'));put(rng_protocol+4,trap('RNG.GetRNG'))
    protocol_registry[(rng_handle,'3152bca5-eade-433d-862e-c01cdc291f44')]=rng_protocol
if options.donor_acpi:
    assert bytes(u.mem_read(ram+0xe000,16))==uuid.UUID('8868e871-e4f1-11d3-bc22-0080c73c8881').bytes_le,'ACPI configuration entry overwritten during firmware initialization'
heap_next=ram+0x20000
allocations={}
page_allocations={}
protocol_opens=set()
firmware_exited=False
kernel_entry=None
runtime_virtual_map=None
for reg,value in [(UC_ARM_REG_R0,handle),(UC_ARM_REG_R1,system),(UC_ARM_REG_SP,stack),
                  (UC_ARM_REG_LR,ram+0x70000)]:u.reg_write(reg,value)
out=dict(scope='Real donor EFI entry under CPU emulation; synthetic tables and explicitly listed metadata/memory services only',
         cpu_model=options.cpu_model+' (emulator control, not a Lumia Scorpion model)',kernel_reached=False)
out['phone_derived_emulation_map']=options.phone_derived_map
out['hardware_allocation_validated']=False
if options.donor_virtual_platform:out['cold_virtual_platform']=cold_platform_record
out['software_console_input']=options.console_input
def code(uc,address,size,data):
    global heap_next,stop_reason_override,firmware_exited,runtime_virtual_map
    if address in services:
        request=dict(service=services[address],address=hex(address),
                             caller_lr=hex(u.reg_read(UC_ARM_REG_LR)),
                             args=[hex(u.reg_read(r)) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]])
        requests.append(request)
        if firmware_exited and (services[address].startswith('BootServices.') or services[address].startswith('Console')):
            request['implemented']='Stopped forbidden post-exit boot-service or console use'
            stop_reason_override='Guest used boot services after ExitBootServices'
            u.emu_stop();return
        if services[address]=='RuntimeServices.SetVirtualAddressMap' and options.exit_boot_services:
            from arm32_runtime_map import validate_runtime_map,convert_pointer,RuntimeMapError
            from armv7_mmu import debug_read
            length,stride,version,pointer=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            status=0x80000003
            if firmware_exited and runtime_virtual_map is None:
                try:
                    if not pointer or length>0x10000:raise RuntimeMapError(0x80000002,'Invalid virtual-map buffer')
                    payload=debug_read(u,pointer,length)
                    required=[dict(type=map_state.descriptors[i].type,physical_start=map_state.descriptors[i].physical_start,pages=map_state.descriptors[i].pages) for i in range(map_state.count) if map_state.descriptors[i].attributes&0x8000000000000000]
                    mapping=validate_runtime_map(payload,stride,version,required)
                    converted_services={}
                    for index,method in enumerate(runtime_names):
                        if method in ('SetVirtualAddressMap','ConvertPointer'):continue
                        old=struct.unpack('<I',u.mem_read(runtime+24+index*4,4))[0]
                        converted_services[runtime+24+index*4]=(old,convert_pointer(mapping,old))
                    converted_system={}
                    for offset in (24,56,68):
                        old=struct.unpack('<I',u.mem_read(system+offset,4))[0]
                        converted_system[system+offset]=convert_pointer(mapping,old)
                    for location,(old,new) in converted_services.items():
                        put(location,new);services[new]=services[old]
                    for location,new in converted_system.items():put(location,new)
                    header(runtime,0x56524553544e5552,80);header(system,0x5453595320494249,72)
                    runtime_virtual_map=mapping
                    for item in mapping:
                        if item['type']==5:u.hook_add(UC_HOOK_CODE,code,begin=item['virtual_start'],end=item['virtual_start']+item['pages']*4096-1)
                    request['runtime_mapping']=mapping;status=0
                except RuntimeMapError as error:
                    status=error.status;request['validation_error']=str(error)
                except (ValueError,UcError) as error:
                    request['validation_error']=str(error)
                    stop_reason_override='Cannot read guest runtime virtual map'
                    request['implemented']='Stopped without applying unvalidated runtime mapping'
                    u.emu_stop();return
            request.update(implemented='Validate all advertised runtime ranges, convert runtime/system table pointers, refresh CRCs and register virtual trap aliases',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address]=='BootServices.ExitBootServices' and options.exit_boot_services:
            image_handle,map_key=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1]]
            request.update(map_key=map_key,current_map_key=map_state.key)
            status=map_library.exit_map(ctypes.byref(map_state),map_key) if image_handle==handle else 0x80000002
            if status==0:
                firmware_exited=True
                for offset in [32,36,40,44,48,52,60]:put(system+offset,0)
                header(system,0x5453595320494249,72)
            request.update(implemented='Compiled C map-key validation; no registered events or active watchdog; disable boot/console interfaces and retain runtime mappings',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address]=='ConsoleInEx.ReadKeyStrokeEx' and 'Windows failed to start' in ''.join(console_output) and re.search(r'Status: (0x[0-9a-fA-F]+)', ''.join(console_output)):
            request['implemented']='Stopped at rendered Boot Manager error awaiting input'
            stop_reason_override='Boot Manager error '+re.search(r'Status: (0x[0-9a-fA-F]+)', ''.join(console_output)).group(1)+' waiting for input'
            u.emu_stop();return
        if services[address].startswith('RNG.') and options.host_rng:
            this,a,b,c=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            status=0x80000002
            if this==rng_protocol:
                if services[address]=='RNG.GetInfo' and a:
                    capacity=struct.unpack('<I',u.mem_read(a,4))[0]
                    put(a,16)
                    if capacity<16:status=0x80000005
                    elif b:u.mem_write(b,host_rng_algorithm);status=0
                elif services[address]=='RNG.GetRNG' and b and c:
                    if a and bytes(u.mem_read(a,16))!=host_rng_algorithm:status=0x80000003
                    elif b>0x100000:status=0x80000009
                    else:u.mem_write(c,secrets.token_bytes(b));status=0
                    request['byte_count']=b
            request.update(implemented='Host OS cryptographic randomness for offline emulation; no Lumia RNG claim',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address].startswith('BlockIO.') and options.donor_storage:
            method=services[address].split('.')[-1]
            this,media_id,lo,hi=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            status=0x80000002
            if this in block_devices:
                backing,backing_offset,backing_size=block_devices[this]
                if method in ('Reset','FlushBlocks'):status=0
                else:
                    count,buffer=struct.unpack('<II',u.mem_read(u.reg_read(UC_ARM_REG_SP),8))
                    lba=lo|(hi<<32);request.update(lba=lba,byte_count=count,backing_byte_offset=backing_offset)
                    if media_id!=1:status=0x8000000d
                    elif count%512:status=0x80000004
                    elif count>0x1000000 or lba*512+count>backing_size or (count and not buffer):status=0x80000002
                    elif method=='WriteBlocks':status=0x80000008
                    else:
                        backing.seek(backing_offset+lba*512);payload=backing.read(count)
                        if len(payload)!=count:raise RuntimeError('Short donor image read')
                        if count:u.mem_write(buffer,payload)
                        status=0
            request['implemented']='Read-only donor image block backend; no physical device access'
            request['status']=hex(status)
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address] in ('RuntimeServices.GetVariable','RuntimeServices.SetVariable') and options.console_input:
            name_pointer,guid_pointer,a,b=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            status=0x80000002
            if name_pointer and guid_pointer:
                variable_name=read_text(name_pointer)
                vendor_guid=str(uuid.UUID(bytes_le=bytes(u.mem_read(guid_pointer,16))))
                request.update(variable_name=variable_name,vendor_guid=vendor_guid)
                key=vendor_guid+':'+str(variable_name)
                if variable_name and services[address].endswith('.GetVariable') and b:
                    record=nvram.get(key) if options.emulated_nvram else None
                    if record is None:status=0x8000000e
                    else:
                        payload=bytes.fromhex(record['data'])
                        capacity=struct.unpack('<I',u.mem_read(b,4))[0]
                        pointer=struct.unpack('<I',u.mem_read(u.reg_read(UC_ARM_REG_SP),4))[0]
                        put(b,len(payload))
                        if a:put(a,record['attributes'])
                        if capacity<len(payload):status=0x80000005
                        elif not pointer:status=0x80000002
                        else:u.mem_write(pointer,payload);status=0
                elif variable_name and services[address].endswith('.SetVariable') and options.emulated_nvram:
                    pointer=struct.unpack('<I',u.mem_read(u.reg_read(UC_ARM_REG_SP),4))[0]
                    if a&~7:status=0x80000003
                    elif b>65536:status=0x80000009
                    elif b==0 or a==0:
                        status=0 if key in nvram else 0x8000000e
                        nvram.pop(key,None)
                    elif not (a&2) or not pointer:status=0x80000002
                    elif key in nvram and nvram[key]['attributes']!=a:status=0x80000002
                    else:
                        nvram[key]=dict(attributes=a,data=bytes(u.mem_read(pointer,b)).hex());status=0
                    if status==0:nvram_file.write_text(json.dumps(nvram,indent=2))
                    request.update(attributes=hex(a),byte_count=b)
                elif services[address].endswith('.SetVariable'):
                    u.emu_stop();return
            request.update(implemented='Separate PC-only emulated variable store' if options.emulated_nvram else 'Empty read-only emulator variable store; no phone SecureBoot state asserted',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address].startswith('ConsoleOut.') and options.console_input:
            this,a,b=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2]]
            method=services[address].split('.')[-1];status=0
            if this!=console:status=0x80000002
            elif method=='QueryMode':
                rows_pointer=u.reg_read(UC_ARM_REG_R3)
                if a!=0:status=0x80000003
                elif not b or not rows_pointer:status=0x80000002
                else:put(b,text_columns);put(rows_pointer,text_rows)
            elif method in ('Reset','ClearScreen'):clear_console()
            elif method=='SetMode':
                if a!=0:status=0x80000003
                else:clear_console()
            elif method=='SetAttribute':
                if a&~0x7f:status=0x80000003
                else:text_state['attribute']=a;sync_console()
            elif method=='SetCursorPosition':
                if a>=text_columns or b>=text_rows:status=0x80000003
                else:text_state.update(column=a,row=b);sync_console()
            elif method=='EnableCursor':text_state['visible']=bool(a);sync_console()
            elif method in ('OutputString','TestString'):
                text=read_text(a)
                if text is None:status=0x80000002
                else:
                    unknown=any(not (32<=ord(ch)<=126 or ch in '\r\n\b') for ch in text)
                    if method=='TestString':status=0x80000003 if unknown else 0
                    else:
                        console_output.append(text);request['text']=text
                        for ch in text:
                            if ch=='\r':text_state['column']=0
                            elif ch=='\n':text_state['row']+=1
                            elif ch=='\b':text_state['column']=max(0,text_state['column']-1)
                            else:
                                text_grid[text_state['row']][text_state['column']]=ch
                                text_state['column']+=1
                                if text_state['column']==text_columns:text_state['column']=0;text_state['row']+=1
                            if text_state['row']==text_rows:
                                text_grid.pop(0);text_grid.append([' ']*text_columns);text_state['row']-=1
                        sync_console();status=1 if unknown else 0
            else:u.emu_stop();return
            request['implemented']='Software 80x25 text console only; no Lumia framebuffer backend'
            request['status']=hex(status)
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
            return
        if services[address]=='RuntimeServices.GetTime' and options.console_input:
            time_pointer=u.reg_read(UC_ARM_REG_R0);capabilities=u.reg_read(UC_ARM_REG_R1)
            if time_pointer and not capabilities:
                now=datetime.datetime.now(datetime.timezone.utc)
                packed=struct.pack('<H6BIhBB',now.year,now.month,now.day,now.hour,now.minute,now.second,0,now.microsecond*1000,0,0,0)
                u.mem_write(time_pointer,packed)
                request['implemented']='Host UTC clock for isolated emulation; no Lumia RTC backend'
                request['status']='0x0'
                u.reg_write(UC_ARM_REG_R0,0);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
                return
        if services[address]=='BootServices.LocateHandle' and options.console_input:
            search,guid_pointer,search_key,size_pointer=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            buffer_pointer=struct.unpack('<I',u.mem_read(u.reg_read(UC_ARM_REG_SP),4))[0]
            if search in (0,2) and size_pointer and (search!=2 or guid_pointer):
                guid=str(uuid.UUID(bytes_le=bytes(u.mem_read(guid_pointer,16)))) if search==2 else None
                request['protocol_guid']=guid
                matches=sorted({h for h,g in protocol_registry if search==0 or g==guid})
                capacity=struct.unpack('<I',u.mem_read(size_pointer,4))[0]
                needed=len(matches)*4
                if not matches:status=0x8000000e
                elif capacity<needed:status=0x80000005
                elif not buffer_pointer:status=0x80000002
                else:
                    u.mem_write(buffer_pointer,struct.pack('<'+'I'*len(matches),*matches));status=0
                put(size_pointer,needed)
                request['implemented']='Explicit protocol registry lookup; absent protocols return EFI_NOT_FOUND'
                request['status']=hex(status);request['matching_handles']=[hex(h) for h in matches]
                u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
                return
        if services[address]=='BootServices.Stall' and options.console_input:
            microseconds=u.reg_read(UC_ARM_REG_R0)
            if microseconds<=1000000:
                deadline=time.perf_counter_ns()+microseconds*1000
                if microseconds>=1000:time.sleep(microseconds/1000000)
                while time.perf_counter_ns()<deadline:pass
                request['implemented']='Bounded host-monotonic minimum delay; CPU performance counters not modeled'
                request['microseconds']=microseconds;request['status']='0x0'
                u.reg_write(UC_ARM_REG_R0,0);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
                return
        if services[address]=='BootServices.SetWatchdogTimer' and options.console_input:
            timeout=u.reg_read(UC_ARM_REG_R0)
            if timeout==0:
                request['implemented']='Disable request accepted by emulator with no running watchdog; no physical watchdog claim'
                request['status']='0x0'
                u.reg_write(UC_ARM_REG_R0,0);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
                return
        if services[address]=='BootServices.ConnectController' and options.donor_storage:
            request.update(implemented='No driver-binding instances installed in this emulator',status='0x8000000e')
            u.reg_write(UC_ARM_REG_R0,0x8000000e);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address]=='BootServices.LocateProtocol' and options.console_input:
            guid_ptr,registration,interface=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2]]
            status=0x80000002
            if guid_ptr and interface and not registration:
                guid=str(uuid.UUID(bytes_le=bytes(u.mem_read(guid_ptr,16))))
                matches=[v for (h,g),v in protocol_registry.items() if g==guid]
                status=0 if matches else 0x8000000e
                if matches:put(interface,matches[0])
                request['protocol_guid']=guid
            request.update(implemented='Explicit protocol registry lookup',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address]=='BootServices.CloseProtocol' and options.console_input:
            device,guid_ptr,agent,controller=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            guid=str(uuid.UUID(bytes_le=bytes(u.mem_read(guid_ptr,16))))
            opened=(device,guid,agent,controller)
            status=0 if opened in protocol_opens else 0x8000000e
            protocol_opens.discard(opened)
            request.update(protocol_guid=guid,implemented='Release tracked nonexclusive protocol open',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address]=='BootServices.OpenProtocol' and options.console_input:
            device,guid_ptr,interface,agent=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            controller,attributes=struct.unpack('<II',u.mem_read(u.reg_read(UC_ARM_REG_SP),8))
            guid=str(uuid.UUID(bytes_le=bytes(u.mem_read(guid_ptr,16))))
            request.update(protocol_guid=guid,controller=hex(controller),attributes=hex(attributes))
            protocol=protocol_registry.get((device,guid))
            if attributes in (1,2,4):
                known_handle=any(h==device for h,g in protocol_registry)
                status=0 if protocol is not None else 0x80000003 if known_handle else 0x80000002
                if attributes!=4:
                    if not interface:status=0x80000002
                    elif status==0:put(interface,protocol)
                    elif status==0x80000003:put(interface,0)
                if status==0 and attributes!=4:protocol_opens.add((device,guid,agent,controller))
                request['implemented']='Registry protocol lookup; BY_HANDLE/GET/TEST only'
                request['status']=hex(status)
                u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
                return
        if input_library is not None and services[address] in ('ConsoleIn.Reset','ConsoleInEx.Reset','ConsoleIn.ReadKeyStroke','ConsoleInEx.ReadKeyStrokeEx','ConsoleInEx.SetState'):
            service=services[address];this=u.reg_read(UC_ARM_REG_R0);argument=u.reg_read(UC_ARM_REG_R1)
            expected=input_ex if service.startswith('ConsoleInEx.') else input_console
            if this!=expected:status=0x80000002
            elif service.endswith('.Reset'):status=input_library.reset(ctypes.byref(input_state))
            elif service.endswith('.SetState'):
                status=input_library.set_state(ctypes.byref(input_state),u.mem_read(argument,1)[0]) if argument else 0x80000002
            elif argument:
                result=KeyData() if service.endswith('Ex') else InputKey()
                method=input_library.read_ex if service.endswith('Ex') else input_library.read_basic
                status=method(ctypes.byref(input_state),ctypes.byref(result))
                if status==0:u.mem_write(argument,bytes(result))
            else:status=0x80000002
            request['implemented']='Compiled C software input queue; no hardware keys injected'
            request['status']=hex(status)
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
            return
        if services[address]=='BootServices.AllocatePages' and map_library is not None:
            mode,memory_type,pages,pointer=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            if pages>0x4000:raise RuntimeError('Probe allocation exceeds 64 MiB resource limit')
            result_address=ctypes.c_uint64(struct.unpack('<Q',u.mem_read(pointer,8))[0])
            status=map_library.allocate_pages(ctypes.byref(map_state),mode,memory_type,pages,ctypes.byref(result_address))
            if status==0:
                u.mem_map(result_address.value,pages*4096)
                u.mem_write(pointer,struct.pack('<Q',result_address.value))
                page_allocations[result_address.value]=pages
            request['implemented']='Compiled C allocation/split/key update, emulation RAM only'
            request['status']=hex(status);request['pages']=pages;request['allocated_address']=hex(result_address.value)
            u.reg_write(UC_ARM_REG_R0,status)
            u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
            return
        if services[address]=='BootServices.FreePages' and map_library is not None:
            low,high,pages=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2]]
            start=low|(high<<32)
            status=0x80000002
            if page_allocations.get(start)==pages:
                status=map_library.release_pages(ctypes.byref(map_state),start,pages)
                if status==0:
                    del page_allocations[start]
                    u.mem_unmap(start,pages*4096)
            request['implemented']='C map release/coalescing with outstanding-allocation ownership check'
            request['status']=hex(status)
            u.reg_write(UC_ARM_REG_R0,status)
            u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
            return
        if services[address]=='BootServices.GetMemoryMap' and map_library is not None:
            a=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            version_pointer=struct.unpack('<I',u.mem_read(u.reg_read(UC_ARM_REG_SP),4))[0]
            capacity=struct.unpack('<I',u.mem_read(a[0],4))[0]
            if capacity>0x10000:raise RuntimeError('Unexpected map buffer capacity')
            n=U(capacity);key=U();stride=U();version=U()
            buffer=ctypes.create_string_buffer(max(capacity,1)) if a[1] else None
            status=map_library.get_map(ctypes.byref(map_state),ctypes.byref(n),buffer,
                                       ctypes.byref(key),ctypes.byref(stride),ctypes.byref(version))
            put(a[0],n.value);put(a[3],stride.value);put(version_pointer,version.value)
            if status==0:
                u.mem_write(a[1],buffer.raw[:n.value]);put(a[2],key.value)
            request['implemented']='Compiled C GetMemoryMap with phone-derived emulation ownership model'
            request['status']=hex(status);request['map_bytes']=n.value
            u.reg_write(UC_ARM_REG_R0,status)
            u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
            return
        if services[address]=='BootServices.HandleProtocol':
            args=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2]]
            guid=str(uuid.UUID(bytes_le=bytes(u.mem_read(args[1],16))))
            request['protocol_guid']=guid
            if options.donor_storage and (args[0],guid) in protocol_registry and args[2]:
                put(args[2],protocol_registry[(args[0],guid)])
                request['implemented']='Explicit offline protocol registry'
                request['status']='0x0'
                u.reg_write(UC_ARM_REG_R0,0);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
            if args[0]==handle and guid=='5b1b31a1-9562-11d2-8e3f-00a0c969723b':
                put(args[2],loaded)
                request['implemented']='Loaded Image Protocol metadata for this mapped image'
                u.reg_write(UC_ARM_REG_R0,0)
                u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
                return
            if args[0]==device_handle and guid=='09576e91-6d3f-11d2-8e39-00a0c969723b':
                put(args[2],device_root_path)
                request['implemented']='Synthetic root device path, not a Lumia hardware path'
                u.reg_write(UC_ARM_REG_R0,0)
                u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
                return
        if services[address]=='BootServices.AllocatePool':
            n=u.reg_read(UC_ARM_REG_R1)
            output=u.reg_read(UC_ARM_REG_R2)
            if 0<n<=0x100000 and heap_next+((n+15)&~15)<ram+0x180000:
                put(output,heap_next)
                allocations[heap_next]=n
                heap_next+=(n+15)&~15
                request['implemented']='Bounded allocation in synthetic emulation RAM'
                u.reg_write(UC_ARM_REG_R0,0)
                u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
                return
        if services[address]=='BootServices.FreePool':
            pointer=u.reg_read(UC_ARM_REG_R0)
            if pointer in allocations:
                del allocations[pointer]
                request['implemented']='Validated release of synthetic pool allocation (no reuse)'
                u.reg_write(UC_ARM_REG_R0,0)
                u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
                return
        u.emu_stop()
demand_ram=None
if options.demand_ram_backing:
    from demand_ram import DemandRam
    demand_ram=DemandRam([(d['physical_start'],d['pages']*4096) for d in model['descriptors'] if d['type']==7])
def invalid(uc,access,address,size,value,data):
    if demand_ram is not None and firmware_exited and demand_ram.try_back(uc,access,address,size):return True
    record=dict(access=access,address=hex(address),size=size,pc=hex(u.reg_read(UC_ARM_REG_PC)))
    record['registers']={name:hex(u.reg_read(reg)) for name,reg in [('r0',UC_ARM_REG_R0),('r1',UC_ARM_REG_R1),('r2',UC_ARM_REG_R2),('r3',UC_ARM_REG_R3),('r4',UC_ARM_REG_R4),('lr',UC_ARM_REG_LR),('sp',UC_ARM_REG_SP),('cpsr',UC_ARM_REG_CPSR)]}
    record['cp15']={name:hex(u.cpr_read(15,0,crn,0,opc2,0,False)) for name,crn,opc2 in [('sctlr',1,0),('ttbr0',2,0),('ttbr1',2,1),('ttbcr',2,2)]}
    try:
        if mmu_setup is not None:
            from armv7_mmu import debug_read
            record['instruction_bytes']=debug_read(u,u.reg_read(UC_ARM_REG_PC),4).hex()
        else:record['instruction_bytes']=bytes(u.mem_read(u.reg_read(UC_ARM_REG_PC),4)).hex()
    except (UcError,ValueError):record['instruction_bytes']=None
    table=int(record['cp15']['ttbr0'],16)&~0x3fff
    if table:
        try:
            (root/'outputs/bootloader/analysis/winload-fault-ttbr0.bin').write_bytes(bytes(u.mem_read(table,0x4000)))
            record['ttbr0_snapshot']='winload-fault-ttbr0.bin'
        except UcError:pass
    faults.append(record)
    return False
u.hook_add(UC_HOOK_CODE,code,begin=traps,end=traps+0xffff)
u.hook_add(UC_HOOK_MEM_INVALID,invalid)
mobile_trace=collections.deque(maxlen=256)
def trace_mobile(uc,address,size,data):
    mobile_trace.append(dict(pc=hex(address),size=size,r0=hex(u.reg_read(UC_ARM_REG_R0)),lr=hex(u.reg_read(UC_ARM_REG_LR)),sp=hex(u.reg_read(UC_ARM_REG_SP))))
if options.trace_mobile:u.hook_add(UC_HOOK_BLOCK,trace_mobile,begin=0x5f9000,end=0x6d3fff)
winload_trace=collections.deque(maxlen=4096)
winload_entry_state=None
winload_checkpoints=[]
def winload_return(uc,address,size,data):
    global stop_reason_override
    stop_reason_override='Donor winload returned '+hex(u.reg_read(UC_ARM_REG_R0))
    u.emu_stop()
def winload_entry_hook(uc,address,size,data):
    global winload_entry_state
    winload_entry_state=dict(pc=hex(address),lr=hex(u.reg_read(UC_ARM_REG_LR)))
    target=u.reg_read(UC_ARM_REG_LR)&~1
    u.hook_add(UC_HOOK_CODE,winload_return,begin=target,end=target)
trace_checkpoint_time=0
last_winload_block=None
repeated_winload_blocks=0
def trace_winload(uc,address,size,data):
    global trace_checkpoint_time,last_winload_block,repeated_winload_blocks
    if address==last_winload_block:
        repeated_winload_blocks+=1
        if repeated_winload_blocks%65536:return
    else:
        last_winload_block=address;repeated_winload_blocks=0
    now=time.monotonic()
    if now-trace_checkpoint_time>=10:
        trace_checkpoint_time=now
        (root/'work/winload-live-checkpoint.json').write_text(json.dumps(dict(pc=hex(address),r0=hex(u.reg_read(UC_ARM_REG_R0)),lr=hex(u.reg_read(UC_ARM_REG_LR)),recent_blocks=list(winload_trace)[-32:])))
    winload_trace.append(dict(pc=hex(address),size=size,r0=hex(u.reg_read(UC_ARM_REG_R0)),r1=hex(u.reg_read(UC_ARM_REG_R1)),r4=hex(u.reg_read(UC_ARM_REG_R4)),lr=hex(u.reg_read(UC_ARM_REG_LR))))
def winload_checkpoint(uc,address,size,data):
    winload_checkpoints.append(dict(rva=hex(address-0x681000),r0=hex(u.reg_read(UC_ARM_REG_R0)),r1=hex(u.reg_read(UC_ARM_REG_R1)),r2=hex(u.reg_read(UC_ARM_REG_R2)),r3=hex(u.reg_read(UC_ARM_REG_R3)),lr=hex(u.reg_read(UC_ARM_REG_LR)),sctlr=hex(u.cpr_read(15,0,1,0,0,0,False)),ttbr0=hex(u.cpr_read(15,0,2,0,0,0,False))))
if options.trace_winload:
    for rva in [0x10092,0x10094,0x43180,0x4318e,0x43198,0x431ce,0x2e792,0x2e7a6]:
        point=0x681000+rva
        u.hook_add(UC_HOOK_CODE,winload_checkpoint,begin=point,end=point)
    u.hook_add(UC_HOOK_CODE,winload_entry_hook,begin=0x6838f4,end=0x6838f4)
    if options.trace_blocks:u.hook_add(UC_HOOK_BLOCK,trace_winload,begin=0x681000,end=0x76ffff)

if options.exit_boot_services:
    import pefile
    from armv7_mmu import debug_read,debug_translate
    kernel_pe=pefile.PE(str(root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe'))
    kernel_entry_rva=kernel_pe.OPTIONAL_HEADER.AddressOfEntryPoint
    def kernel_entry_hook(uc,address,size,data):
        global kernel_entry,stop_reason_override
        if kernel_entry is not None or not firmware_exited or address&4095!=(kernel_entry_rva&~1)&4095:return
        candidate=address-(kernel_entry_rva&~1)
        if candidate&4095:return
        try:
            head=debug_read(u,candidate,4096)
            if head[:2]!=b'MZ':return
            pe_offset=struct.unpack_from('<I',head,60)[0]
            if pe_offset+96>len(head) or head[pe_offset:pe_offset+4]!=b'PE\0\0':return
            entry_rva=struct.unpack_from('<I',head,pe_offset+40)[0]
            image_size=struct.unpack_from('<I',head,pe_offset+80)[0]
            if entry_rva!=kernel_entry_rva or image_size!=kernel_pe.OPTIONAL_HEADER.SizeOfImage:return
            instruction=debug_read(u,address,4)
            if instruction!=kernel_pe.get_data(kernel_entry_rva&~1,4):return
            kernel_entry=dict(virtual_pc=hex(address),physical_pc=hex(debug_translate(u,address)),image_base=hex(candidate),entry_rva=hex(entry_rva),image_size=image_size,instruction_bytes=instruction.hex(),loader_block_r0=hex(u.reg_read(UC_ARM_REG_R0)))
            if not options.no_report:
                evidence=root/'outputs/bootloader/analysis'/('kernel-driver-entry-evidence' if options.kernel_instructions else 'kernel-entry-evidence')
                evidence.mkdir(exist_ok=True)
                (evidence/'pe-header.bin').write_bytes(head)
                entry_code=debug_read(u,address,128)
                (evidence/'entry-code.bin').write_bytes(entry_code)
                (evidence/'loader-block-first256.bin').write_bytes(debug_read(u,u.reg_read(UC_ARM_REG_R0),256))
                kernel_entry['entry_first128_match_donor']=entry_code==kernel_pe.get_data(kernel_entry_rva&~1,128)
                kernel_entry['cpsr']=hex(u.reg_read(UC_ARM_REG_CPSR))
                kernel_entry['sp']=hex(u.reg_read(UC_ARM_REG_SP))
                kernel_entry['cp15']={name:hex(u.cpr_read(15,0,crn,0,opc2,0,False)) for name,crn,opc2 in [('sctlr',1,0),('ttbr0',2,0),('ttbr1',2,1),('ttbcr',2,2)]}
            stop_reason_override='NT kernel entry reached (stopped before first instruction)'
            u.emu_stop()
        except (ValueError,UcError,struct.error):return
    u.hook_add(UC_HOOK_BLOCK,kernel_entry_hook,begin=0x80000000,end=0xffffffff)
device_checkpoints=[]
def device_checkpoint(uc,address,size,info):
    image_base,checkpoints=info
    rva=address-image_base
    if rva not in checkpoints:return
    device_checkpoints.append(dict(pc=hex(address),base=hex(image_base),rva=hex(rva),r0=hex(u.reg_read(UC_ARM_REG_R0)),r1=hex(u.reg_read(UC_ARM_REG_R1)),r2=hex(u.reg_read(UC_ARM_REG_R2)),r3=hex(u.reg_read(UC_ARM_REG_R3)),lr=hex(u.reg_read(UC_ARM_REG_LR))))
if options.trace_device:
    # Original donor instruction boundaries, instrumented at both observed image bases.
    import pefile
    donor=pefile.PE(str(root/'outputs/extracted/lumia520-mainos/Windows/System32/Boot/winload.efi'))
    decoder=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
    checkpoints=set()
    for first,length in [(0x28f4,0xe0),(0x29e8,0xa00),(0x2e6b0,0x2b0)]:
        for ins in decoder.disasm(donor.get_data(first,length),first):
            if ins.mnemonic in ('bl','blx'):checkpoints.add(ins.address+ins.size)
    for image_base in [0x681000,0x80000000]:
        for first,length in [(0x28f4,0xae0),(0x2e6b0,0x2b0)]:
            u.hook_add(UC_HOOK_BLOCK,device_checkpoint,(image_base,checkpoints),begin=image_base+first,end=image_base+first+length-1)

completed_chunks=0
try:
    next_entry=entry
    for chunk in range(options.instruction_chunks):
        u.emu_start(next_entry,ram+0x70000,count=options.instruction_budget)
        completed_chunks=chunk+1
        out['stop_reason']='guest requested system reset (not executed)' if requests and requests[-1]['service']=='RuntimeServices.ResetSystem' else 'unimplemented firmware service request' if requests and 'implemented' not in requests[-1] else 'EFI entry returned' if u.reg_read(UC_ARM_REG_PC)==ram+0x70000 else 'instruction budget exhausted'
        if stop_reason_override or out['stop_reason']!='instruction budget exhausted':break
        next_entry=u.reg_read(UC_ARM_REG_PC)|(1 if u.reg_read(UC_ARM_REG_CPSR)&32 else 0)
        if chunk+1<options.instruction_chunks and not options.no_report:(root/'work/probe-chunk-progress.json').write_text(json.dumps(dict(completed_chunks=completed_chunks,pc=hex(next_entry),requests=len(requests))))
except UcError as error:out['stop_reason']=str(error)
out['completed_instruction_chunks']=completed_chunks
out['max_instruction_chunks']=options.instruction_chunks
if stop_reason_override:out['stop_reason']=stop_reason_override
kernel_blocks=collections.deque(maxlen=64)
kernel_debug_events=[]
cpu_gate_experiment=[]
local_tlbi_experiment=[]
debug_disabled_experiment=[]
kernel_chunk_progress=[]
translation_abort_events=[]
native_exception_diagnostics=[]
debug_notification_events=[]
hal_timer_trace=[]
timer_stall_events=[]
timer_irq_events=[]
clock_initialization_events=[]
timer_irq_request=None
timer_irq_poll_blocks=0
irq_resume_count=0
kernel_instruction_estimate=0
kernel_tb_counts={}
kernel_wall_started=None
live_pause_checker=None
cycle_counter_model=dict(enabled=options.emulate_cycle_counter,reads=0,writes=0,frequency_hz=5000000,scope="Host-monotonic offline counter control, not measured phone timing")
yield_hint_emulation=dict(enabled=options.emulate_yield_hint,count=0,scope="Verified HAL/kernel Thumb hint sites, single emulated CPU only")
if kernel_entry is not None and options.kernel_instructions:
    from armv7_mmu import debug_read
    def kernel_debug_stop(uc,address,size,label):
        global stop_reason_override
        registers={f'r{i}':hex(u.reg_read(reg)) for i,reg in enumerate([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11,UC_ARM_REG_R12])}
        registers.update(sp=hex(u.reg_read(UC_ARM_REG_SP)),lr=hex(u.reg_read(UC_ARM_REG_LR)),cpsr=hex(u.reg_read(UC_ARM_REG_CPSR)))
        record=dict(kind=label,pc=hex(address),rva=hex(address-int(kernel_entry['image_base'],16)),registers=registers,memory={})
        for name in ['r1','r2','r3','sp']:
            pointer=int(registers[name],16)
            try:
                data=debug_read(u,pointer,128)
                record['memory'][name]=dict(hex=data.hex(),ascii=''.join(chr(b) if 32<=b<127 else '.' for b in data))
            except (ValueError,UcError):pass
        kernel_debug_events.append(record)
        stop_reason_override='Kernel debug stop: '+label
        u.emu_stop()
    image_base=int(kernel_entry['image_base'],16)
    if options.emulate_yield_hint:
        hal_init_import=next(i for d in kernel_pe.DIRECTORY_ENTRY_IMPORT if d.dll.lower()==b'hal.dll' for i in d.imports if i.name==b'HalInitSystem')
        iat=image_base+hal_init_import.address-kernel_pe.OPTIONAL_HEADER.ImageBase
        hal_base=(struct.unpack('<I',debug_read(u,iat,4))[0]&~1)-0x2b038
        hint_plan=json.loads((root/'outputs/driver-port/cpu-experiments/hal-yield-sites.json').read_text())
        yield_hint_emulation['executed_rvas']={}
        def yield_hint(uc,address,size,rva):
            if size!=2 or not uc.reg_read(UC_ARM_REG_CPSR)&32:return
            assert debug_read(uc,address,2)==bytes.fromhex('10bf'),'Executed HAL hint bytes changed'
            if instruction_clock and rva in [0x7362,0x8cb8,0x8d1a]:instruction_clock.advance_wait()
            yield_hint_emulation['count']+=1
            key=hex(rva);yield_hint_emulation['executed_rvas'][key]=yield_hint_emulation['executed_rvas'].get(key,0)+1
            uc.reg_write(UC_ARM_REG_PC,(address+2)|1)
        for rva in hint_plan['rvas']:
            address=hal_base+rva
            # Some literal encodings may relocate; validate actual bytes on execution.
            u.hook_add(UC_HOOK_CODE,yield_hint,rva,begin=address,end=address)
        from arm_yield_hint import consume_yield
        kernel_yield_rvas=[0x2370d6,0x1f2be,0x1f300]
        for rva in kernel_yield_rvas:
            assert debug_read(u,image_base+rva,2)==bytes.fromhex('10bf'),'Kernel YIELD signature mismatch'
        yield_hint_emulation['kernel_executed_rvas']={}
        def kernel_yield_hint(uc,address,size,rva):
            if consume_yield(uc,address,size,debug_read):
                key=hex(rva);counts=yield_hint_emulation['kernel_executed_rvas'];counts[key]=counts.get(key,0)+1
        for rva in kernel_yield_rvas:
            u.hook_add(UC_HOOK_CODE,kernel_yield_hint,rva,begin=image_base+rva,end=image_base+rva)
        if options.emulate_cycle_counter:
            from emulated_cycle_counter import EmulatedCycleCounter
            counter=EmulatedCycleCounter(clock=instruction_clock.now) if instruction_clock else EmulatedCycleCounter()
            for offset,expected in [(0x1e1c,'19ee1d0f'),(0x1e44,'09ee1d0f')]:
                assert debug_read(u,hal_base+offset,4).hex()==expected,'HAL counter instruction mismatch'
            def read_cycle_counter(uc,address,size,data):
                value=counter.read32();uc.reg_write(UC_ARM_REG_R0,value)
                cycle_counter_model['reads']+=1;cycle_counter_model['last_read']=hex(value)
                uc.reg_write(UC_ARM_REG_PC,(address+4)|1)
            def write_cycle_counter(uc,address,size,data):
                counter.write32(uc.reg_read(UC_ARM_REG_R0));cycle_counter_model['writes']+=1
                uc.reg_write(UC_ARM_REG_PC,(address+4)|1)
            u.hook_add(UC_HOOK_CODE,read_cycle_counter,begin=hal_base+0x1e1c,end=hal_base+0x1e1c)
            u.hook_add(UC_HOOK_CODE,write_cycle_counter,begin=hal_base+0x1e44,end=hal_base+0x1e44)

    if options.deliver_timer_irqs:
        def clock_init_entry(uc,address,size,label):
            if len(clock_initialization_events)>=16:return
            lr=uc.reg_read(UC_ARM_REG_LR)&~1;sp=uc.reg_read(UC_ARM_REG_SP)
            event=dict(function=label,caller=hex(lr),entry_sp=hex(sp),returned=False)
            clock_initialization_events.append(event)
            def clock_return(uc,address,size,event):
                global stop_reason_override
                if event['returned'] or uc.reg_read(UC_ARM_REG_SP)!=int(event['entry_sp'],16):return
                event.update(returned=True,result=hex(uc.reg_read(UC_ARM_REG_R0)),irq_entries=len(timer_irq_events),gic_acknowledgements=len(gic_model.acknowledgements),gic_eois=len(gic_model.eois))
                if options.stop_after_clock_init and event['function']=='HalpTimerInitializeClock' and uc.reg_read(UC_ARM_REG_R0)==0:
                    stop_reason_override='Native HAL clock initialization returned success (bounded milestone)';uc.emu_stop()
            u.hook_add(UC_HOOK_CODE,clock_return,event,begin=lr,end=lr)
        for rva,label in [(0x9968,'HalpTimerInitializeClock'),(0x86f8,'HalpTimerWaitForPhase0Interrupt')]:
            u.hook_add(UC_HOOK_CODE,clock_init_entry,label,begin=hal_base+rva,end=hal_base+rva)
    if options.emulate_qcom_timers:
        def timer_stall_entry(uc,address,size,data):
            if len(timer_stall_events)>=16:return
            lr=uc.reg_read(UC_ARM_REG_LR)&~1;sp=uc.reg_read(UC_ARM_REG_SP)
            event=dict(timer=hex(uc.reg_read(UC_ARM_REG_R0)),caller=hex(lr),entry_sp=hex(sp),requested_microseconds=uc.reg_read(UC_ARM_REG_R2)|(uc.reg_read(UC_ARM_REG_R3)<<32),returned=False)
            timer_stall_events.append(event)
            def timer_stall_return(uc,pc,size,event):
                if not event['returned'] and uc.reg_read(UC_ARM_REG_SP)==int(event['entry_sp'],16):event['returned']=True
            u.hook_add(UC_HOOK_CODE,timer_stall_return,event,begin=lr,end=lr)
        u.hook_add(UC_HOOK_CODE,timer_stall_entry,begin=hal_base+0x8c18,end=hal_base+0x8c18)
    if options.trace_hal_timers:
        from armv7_mmu import debug_read
        def trace_timer(uc,address,size,label):
            if len(hal_timer_trace)>=16:return
            record=dict(site=label,pc=hex(address),r0=hex(uc.reg_read(UC_ARM_REG_R0)),r1=hex(uc.reg_read(UC_ARM_REG_R1)),r6=hex(uc.reg_read(UC_ARM_REG_R6)))
            pointer=uc.reg_read(UC_ARM_REG_R0) if label=='stall-entry' else uc.reg_read(UC_ARM_REG_R6)
            try:
                raw=debug_read(uc,pointer,256);record['descriptor']=dict(address=hex(pointer),hex=raw.hex())
                callback=struct.unpack_from('<I',raw,0x58)[0];context=struct.unpack_from('<I',raw,0x3c)[0]
                record.update(callback=hex(callback),context=hex(context))
                record['callback_code']=debug_read(uc,callback&~1,96).hex()
                if context:record['context_data']=debug_read(uc,context,128).hex()
            except (ValueError,UcError):pass
            hal_timer_trace.append(record)
        for rva,label in [(0x8c18,'stall-entry'),(0x8cd6,'counter-return')]:
            u.hook_add(UC_HOOK_CODE,trace_timer,label,begin=hal_base+rva,end=hal_base+rva)
    if options.experiment_no_hw_debug:
        from armv7_mmu import debug_translate
        plan=json.loads((root/'outputs/driver-port/cpu-experiments/debug-disabled-plan.json').read_text())
        replacement=bytes.fromhex(plan['replacement'])
        for site in plan['sites']:
            address=image_base+int(site['rva'],16)
            assert debug_read(u,address,len(replacement)).hex()==site['original'],'Debug fallback donor byte mismatch'
            u.mem_write(debug_translate(u,address),replacement)
            record=dict(site,replacement=replacement.hex(),scope=plan['scope'],executions=[])
            debug_disabled_experiment.append(record)
            def debug_fallback_hit(uc,pc,size,record):
                thread=uc.cpr_read(15,0,13,0,4,0,False)
                record['executions'].append(dict(thread_pointer=hex(thread),per_cpu_base=hex(thread&~4095),caller_lr=hex(uc.reg_read(UC_ARM_REG_LR))))
            u.hook_add(UC_HOOK_CODE,debug_fallback_hit,record,begin=address,end=address)
        u.ctl_flush_tb()
    if options.experiment_local_tlbi:
        from local_tlbi_adapter import scan_sites,install_sites
        install_sites(u,image_base,scan_sites(kernel_pe),debug_read,local_tlbi_experiment,'ntoskrnl.exe')
        hal_source=pefile.PE(str(root/'outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL'))
        hal_import=next(i for d in kernel_pe.DIRECTORY_ENTRY_IMPORT if d.dll.lower()==b'hal.dll' for i in d.imports if i.name==b'HalInitSystem')
        hal_iat=image_base+hal_import.address-kernel_pe.OPTIONAL_HEADER.ImageBase
        # Derive from the named exported function, not the image entry point.
        hal_init=next(e.address for e in hal_source.DIRECTORY_ENTRY_EXPORT.symbols if e.name==b'HalInitSystem')
        mapped_hal=(struct.unpack('<I',debug_read(u,hal_iat,4))[0]&~1)-(hal_init&~1)
        install_sites(u,mapped_hal,scan_sites(hal_source),debug_read,local_tlbi_experiment,'HAL.DLL')
    if options.experiment_skip_cpu_gates:
        # Emulator control only. Preserve all donor bytes and actual CP15 ID values.
        expected={0x23918a:'c1f0b683',0x23919a:'c1f0ae83',0x2391aa:'c1f0a683',0x2391cc:'c1f08c83',0x2391da:'c1f08583'}
        for gate,encoding in expected.items():
            assert debug_read(u,image_base+gate,4).hex()==encoding,'Donor gate byte mismatch'
        def skip_cpu_gate(uc,address,size,rva):
            cpu_gate_experiment.append(dict(rva=hex(rva),original_bytes=expected[rva],action='emulator PC skips conditional branch; no CPU capability implemented',r3=hex(uc.reg_read(UC_ARM_REG_R3))))
            uc.reg_write(UC_ARM_REG_PC,(address+4)|1)
        for gate in expected:
            u.hook_add(UC_HOOK_CODE,skip_cpu_gate,gate,begin=image_base+gate,end=image_base+gate)

    for exported in kernel_pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if exported.name==b'KeBugCheckEx':
            point=image_base+(exported.address&~1)
            u.hook_add(UC_HOOK_CODE,kernel_debug_stop,'KeBugCheckEx',begin=point,end=point)
    for rva in [0x21514,0x21518,0x2151c]:
        point=image_base+rva
        u.hook_add(UC_HOOK_CODE,kernel_debug_stop,'donor Thumb debugger trap',begin=point,end=point)
    def kernel_block(uc,address,size,data):
        global timer_irq_request,timer_irq_poll_blocks,stop_reason_override,kernel_instruction_estimate
        kernel_blocks.append(dict(pc=hex(address),r0=hex(u.reg_read(UC_ARM_REG_R0)),lr=hex(u.reg_read(UC_ARM_REG_LR))))
        if stop_reason_override:return
        timer_irq_poll_blocks+=1
        if timer_irq_poll_blocks%32==0:
            if live_pause_checker is not None and live_pause_checker():
                stop_reason_override='Live probe paused by user request';uc.emu_stop();return
            if time.perf_counter()-kernel_wall_started>options.kernel_time_limit:
                stop_reason_override='Kernel-stage wall-time safety limit reached';uc.emu_stop();return
            if options.deliver_timer_irqs:
                bank=qcom_timer_banks[0x0208a000]
                gic_model.set_line(17,bank.dgt.poll_irq());gic_model.set_line(18,bank.gpt.poll_irq())
                irq=gic_model.next_irq()
                if irq!=1023 and not uc.reg_read(UC_ARM_REG_CPSR)&0x80:
                    if len(timer_irq_events)>=options.max_timer_irqs:
                        stop_reason_override='Bounded timer IRQ delivery limit reached';uc.emu_stop();return
                    timer_irq_request=irq;uc.emu_stop();return
        key=(address,size,bool(uc.reg_read(UC_ARM_REG_CPSR)&32))
        if key not in kernel_tb_counts:
            tb=uc.ctl_request_cache(address)
            kernel_tb_counts[key]=tb[1] if tb[0]==address and tb[2]==size else max(1,(size+1)//2 if key[2] else (size+3)//4)
        kernel_instruction_estimate+=kernel_tb_counts[key]
        if instruction_clock:instruction_clock.advance_instructions(kernel_tb_counts[key])

    u.hook_add(UC_HOOK_BLOCK,kernel_block)
    if options.emulate_debug_notifications:
        from debug_notifications import handle_symbol_notification,SIGNATURE
        notification_point=image_base+0x21548
        assert debug_read(u,notification_point,8)==SIGNATURE,'Unexpected donor DebugService2 bytes'
        def debug_notification_invalid(uc,data):
            if len(debug_notification_events)>=1024:return False
            event=handle_symbol_notification(uc,notification_point,debug_read)
            if event is None:return False
            debug_notification_events.append(event);return True
        u.hook_add(UC_HOOK_INSN_INVALID,debug_notification_invalid)
    if options.deliver_translation_aborts:
        from arm_data_abort import enter_translation_abort
        from arm_fault_diagnostics import diagnose_access,describe_mapping
        def kernel_exception(uc,number,data):
            global stop_reason_override,svc_total
            if number==13:
                from scm_power_control import reject_power
                if reject_power(uc,globals(),number):return
            if number==2:
                from arm_svc_entry import enter_svc
                svc_total=globals().get('svc_total',0)
                if svc_total>=16384:
                    stop_reason_override='Bounded SVC delivery limit reached';uc.emu_stop();return
                event=enter_svc(uc,number)
                if event is not None:
                    events=globals().setdefault('svc_events',[]);events.append(event)
                    if len(events)>128:del events[:-128]
                    svc_total+=1;out['svc_delivery']=dict(total=svc_total,events=events,limit=16384)
                    print('SVC_ENTRY '+json.dumps(event),flush=True);return
            if len(translation_abort_events)>=options.max_native_faults:
                stop_reason_override='Bounded translation-abort delivery limit reached';uc.emu_stop();return
            try:
                diagnostic=dict(exception=number,pc=hex(uc.reg_read(UC_ARM_REG_PC)));native_exception_diagnostics.append(diagnostic)
                diagnostic.update(diagnose_access(uc,number))
                print('KERNEL_EXCEPTION_DIAGNOSTIC '+json.dumps(diagnostic),flush=True)
                event=enter_translation_abort(uc,number) if diagnostic.get('access') else None
            except (ValueError,UcError) as error:
                stop_reason_override='Data-abort diagnostic failed: '+str(error);uc.emu_stop();return
            if event is None:
                stop_reason_override=f'Unsupported native CPU exception {number} at {hex(uc.reg_read(UC_ARM_REG_PC))}';uc.emu_stop();return
            translation_abort_events.append(event)
            fault_pc=int(event['fault_pc'],16);access=event['access'];event['native_retry']=dict(attempts=0,completed=False)
            def watch_retry(uc,address,size,record):
                retry=record['native_retry'];access=record['access']
                if retry['completed']:return
                if address==int(record['fault_pc'],16):
                    retry['attempts']+=1
                    if access.get('execute'):access['instruction_size']=size;access['size']=size
                    return
                if not retry['attempts']:return
                if address!=int(record['fault_pc'],16)+access['instruction_size']:return
                try:
                    target=int(access['address'],16)
                    retry.update(completed=True,next_pc=hex(address),mapping=describe_mapping(uc,target,access['write'],access['size']),value_hex=debug_read(uc,target,access['size']).hex())
                    if access.get('writeback'):
                        from arm_fault_diagnostics import REGS
                        retry['base_after']=hex(uc.reg_read(REGS[access['base_register']]))
                        retry['writeback_matches']=retry['base_after']==access['expected_base_after']
                    print('KERNEL_FAULT_RETRY '+json.dumps(record),flush=True)
                except (ValueError,UcError) as error:retry['observation_error']=str(error)
            uc.hook_add(UC_HOOK_CODE,watch_retry,event,begin=fault_pc,end=fault_pc+4)
        u.hook_add(UC_HOOK_INTR,kernel_exception)
    stop_reason_override=None
    kernel_wall_started=time.perf_counter()
    if options.donor_virtual_platform:
        from donor_virtual_platform import prepare_kernel
        from live_kernel_runtime import resume_kernel
        prepare_kernel(globals())
        resume_kernel(globals(),options.kernel_chunks)
    for kernel_chunk in range(0 if options.donor_virtual_platform else options.kernel_chunks):
        chunk_start_estimate=kernel_instruction_estimate
        try:
            while True:
                remaining=options.kernel_instructions-(kernel_instruction_estimate-chunk_start_estimate)
                if remaining<=0:break
                next_pc=u.reg_read(UC_ARM_REG_PC)|(1 if u.reg_read(UC_ARM_REG_CPSR)&32 else 0)
                u.emu_start(next_pc,ram+0x70000,count=remaining)
                if timer_irq_request is None:break
                from arm_irq_entry import enter_irq
                irq=timer_irq_request;timer_irq_request=None
                event=enter_irq(u)
                if event is None:raise RuntimeError('IRQ became masked at a paused block boundary')
                event['irq']=irq;timer_irq_events.append(event);irq_resume_count+=1
            out['stop_reason']=stop_reason_override or 'Bounded kernel instruction probe completed'
        except (UcError,RuntimeError) as error:out['stop_reason']='Kernel probe: '+str(error)
        progress=dict(chunk=kernel_chunk+1,estimated_kernel_instructions=kernel_instruction_estimate,irq_entries=len(timer_irq_events),pc=hex(u.reg_read(UC_ARM_REG_PC)),stop=out['stop_reason'])
        kernel_chunk_progress.append(progress)
        print('KERNEL_PROGRESS '+json.dumps(progress),flush=True)
        if out['stop_reason']!='Bounded kernel instruction probe completed':break
hal_acpi_state=None
if kernel_entry is not None and options.kernel_instructions:
    from armv7_mmu import debug_read
    for imported_dll in kernel_pe.DIRECTORY_ENTRY_IMPORT:
        if imported_dll.dll.lower()!=b'hal.dll':continue
        for imported in imported_dll.imports:
            if imported.name!=b'HalInitSystem':continue
            try:
                iat=int(kernel_entry['image_base'],16)+imported.address-kernel_pe.OPTIONAL_HEADER.ImageBase
                init=struct.unpack('<I',debug_read(u,iat,4))[0]
                hal_base=(init&~1)-0x2b038
                hal_acpi_state=dict(image_base=hex(hal_base),hal_init_pointer=hex(init),globals={})
                for label,rva,size in [('HalpNumaInitializationComplete',0x1eaa0,4),('HalpInterruptMaxProcessors',0x1e960,4),('HalpAcpiTablePointers',0x1e924,16)]:
                    hal_acpi_state['globals'][label]=debug_read(u,hal_base+rva,size).hex()
            except (ValueError,UcError,struct.error):pass
out['hal_acpi_state']=hal_acpi_state
kernel_stop_state=None
if kernel_entry is not None and options.kernel_instructions:
    from armv7_mmu import debug_read
    register_ids=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11,UC_ARM_REG_R12]
    kernel_stop_state=dict(registers={f'r{i}':hex(u.reg_read(reg)) for i,reg in enumerate(register_ids)},memory={})
    kernel_stop_state['registers'].update(pc=hex(u.reg_read(UC_ARM_REG_PC)),lr=hex(u.reg_read(UC_ARM_REG_LR)),sp=hex(u.reg_read(UC_ARM_REG_SP)),cpsr=hex(u.reg_read(UC_ARM_REG_CPSR)))
    kernel_stop_state['cp15_fault_state']={}
    for label,crn,crm,op2 in [('DFSR',5,0,0),('IFSR',5,0,1),('DFAR',6,0,0),('IFAR',6,0,2),('SCTLR',1,0,0),('TTBR0',2,0,0),('TTBR1',2,0,1),('TTBCR',2,0,2),('DACR',3,0,0)]:
        try:kernel_stop_state['cp15_fault_state'][label]=hex(u.cpr_read(15,0,crn,crm,op2,0,False))
        except UcError:pass
    for name,length in [('pc',64),('lr',32),('sp',256)]:
        pointer=int(kernel_stop_state['registers'][name],16)&~1
        try:kernel_stop_state['memory'][name]=dict(address=hex(pointer),hex=debug_read(u,pointer,length).hex())
        except (ValueError,UcError):pass
out['donor_acpi']=acpi_configuration
out['kernel_stop_state']=kernel_stop_state
out['translation_abort_delivery']=dict(enabled=options.deliver_translation_aborts,limit=options.max_native_faults,events=translation_abort_events)
out['native_exception_diagnostics']=native_exception_diagnostics
out['debug_notification_delivery']=dict(enabled=options.emulate_debug_notifications,events=debug_notification_events)
out['debug_disabled_experiment']=debug_disabled_experiment
out['local_tlbi_experiment']=local_tlbi_experiment
out['firmware_vfp_access']=dict(enabled=options.firmware_vfp_access,nsacr=hex(u.cpr_read(15,0,1,1,2,0,False)),scope='Emulator firmware coprocessor access permission, not a physical phone measurement')
out['cpu_gate_experiment']=dict(enabled=options.experiment_skip_cpu_gates,scope='Emulator-only branch bypass; not a CPU compatibility fix or flashable patch',events=cpu_gate_experiment)
out['kernel_debug_events']=kernel_debug_events
out['clock_initialization_events']=clock_initialization_events
out['timer_irq_delivery']=dict(enabled=options.deliver_timer_irqs,events=timer_irq_events,extra_bounded_resumes=irq_resume_count,instruction_accounting='Shared block-based estimate across IRQ continuations; final partial blocks may overcount, not an exact retired-instruction total')
out['gic_register_model']=dict(enabled=gic_model is not None,scope='Register initialization only; no CPU IRQ injection',accesses=gic_accesses,acknowledgements=gic_model.acknowledgements if gic_model else [],eois=gic_model.eois if gic_model else [],cpu=gic_model.cpu if gic_model else {},enabled_words=gic_model.enabled[:9] if gic_model else [],pending_words=gic_model.pending[:9] if gic_model else [])
out['qcom_timer_model']=dict(enabled=options.emulate_qcom_timers,scope='Donor MMIO counting control; no hardware timer interrupts delivered or phone compatibility established',accesses=qcom_timer_accesses,reads=sum(b.reads for b in qcom_timer_banks.values()),writes=qcom_timer_bank.writes if qcom_timer_bank else [],banks={hex(base):dict(reads=b.reads,writes=b.writes,gpt_enable=b.gpt.enable,dgt_enable=b.dgt.enable) for base,b in qcom_timer_banks.items()},stall_events=timer_stall_events)
out['hal_timer_trace']=hal_timer_trace
out['cycle_counter_model']=cycle_counter_model
out['yield_hint_emulation']=yield_hint_emulation
out['kernel_chunk_progress']=kernel_chunk_progress
out['instruction_clock']=dict(enabled=options.instruction_clock,scope='Declared 1 GHz instruction-rate control with 10 microsecond advances at known HAL delay hints; not measured hardware timing',nanoseconds=instruction_clock.ns if instruction_clock else 0,wait_advances=instruction_clock.wait_advances if instruction_clock else 0)
out['demand_ram_backing']=dict(enabled=options.demand_ram_backing,pages=len(demand_ram.pages) if demand_ram else 0,bytes=len(demand_ram.pages)*4096 if demand_ram else 0,first_pages=[hex(x) for x in sorted(demand_ram.pages)[:16]] if demand_ram else [])
out['kernel_instruction_estimate']=kernel_instruction_estimate
out['kernel_wall_seconds']=time.perf_counter()-kernel_wall_started if kernel_wall_started else 0
out['kernel_max_chunks']=options.kernel_chunks
out['kernel_instruction_budget']=options.kernel_instructions
out['kernel_blocks']=list(kernel_blocks)
out['kernel_reached']=kernel_entry is not None
out['kernel_entry']=kernel_entry
out['runtime_virtual_map']=runtime_virtual_map
out['firmware_exited']=firmware_exited
out['whole_donor_disk']=options.whole_donor_disk
out['device_checkpoints']=device_checkpoints
out['winload_checkpoints']=winload_checkpoints
out['winload_entry']=winload_entry_state
out['winload_trace']=list(winload_trace)
out['ram_uncached_capability']=options.ram_uncached
out['firmware_mmu']=mmu_setup
out['donor_disk_backend']=disk.info if options.donor_storage and options.direct_ffu else dict(type='materialized disk image')
out['donor_disk_partitions']=options.donor_disk
out['emulated_nvram']=options.emulated_nvram
out['host_rng']=options.host_rng
out['donor_storage_device_path']=options.donor_storage
out['mobile_trace']=list(mobile_trace)
out['mapped_pe_images']=[]
for allocation,pages in page_allocations.items():
    head=bytes(u.mem_read(allocation,min(pages*4096,4096)))
    if head[:2]==b'MZ':
        pe_offset=struct.unpack_from('<I',head,60)[0]
        if pe_offset+96<=len(head) and head[pe_offset:pe_offset+4]==b'PE\0\0':
            out['mapped_pe_images'].append(dict(base=hex(allocation),entry_rva=hex(struct.unpack_from('<I',head,pe_offset+40)[0]),preferred_base=hex(struct.unpack_from('<I',head,pe_offset+52)[0]),image_size=struct.unpack_from('<I',head,pe_offset+80)[0]))
out['instruction_budget']=options.instruction_budget
out.update(requests=requests,faults=faults,pc=hex(u.reg_read(UC_ARM_REG_PC)))
if options.console_input:
    out['console_output']=''.join(console_output)
    if not options.no_report:(root/'outputs/bootloader/analysis/console-output.txt').write_text(''.join(console_output),encoding='utf-8',errors='replace')
pc=u.reg_read(UC_ARM_REG_PC)
try:
    cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB if u.reg_read(UC_ARM_REG_CPSR)&32 else CS_MODE_ARM)
    out['stopped_instruction']=[f'{i.mnemonic} {i.op_str}' for i in cs.disasm(bytes(u.mem_read(pc,4)),pc)]
except UcError:pass
name='efi-mmu-uc-probe.json' if options.ram_uncached else 'efi-mmu-probe.json' if options.firmware_mmu else 'efi-donor-disk-probe.json' if options.donor_disk else 'efi-nvram-probe.json' if options.emulated_nvram else 'efi-host-rng-probe.json' if options.host_rng else 'efi-donor-storage-probe.json' if options.donor_storage else 'efi-console-probe.json' if options.console_input else 'efi-entry-map-probe.json' if options.phone_derived_map else 'efi-entry-probe.json'
if options.report_name:name=options.report_name
if not options.no_report:(root/'outputs/bootloader/analysis'/name).write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))

