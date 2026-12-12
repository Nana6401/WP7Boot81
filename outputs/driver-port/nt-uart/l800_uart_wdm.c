#define _ARM_ 1
#define _KERNEL_MODE 1
#define NTDDI_VERSION 0x06020000
#include <ntddk.h>
#include <stddef.h>
#include "l800_uart_ioctl.h"
#include "../uart/uartdm_mmio.h"
#include "../uart/lumia800_uart_profile.h"
/* Diagnostic transmit-only WDM function driver. A powered platform bus must
 * supply the exact translated resource. Physical I/O stays disarmed until a
 * trusted kernel board component confirms clocks, pins and exclusive ownership.
 * This is not a COM-port replacement or a board clock/pin driver. */
static const GUID InterfaceGuid={0x9bcda6ec,0x8f2f,0x45a7,{0xaa,0x16,0x73,0xc2,0x65,0x12,0xb0,0x6e}};
typedef struct _EXT {
    PDEVICE_OBJECT Self,Lower;
    IO_REMOVE_LOCK RemoveLock;
    FAST_MUTEX Mutex;
    UNICODE_STRING InterfaceName;
    PVOID Mapping;
    BOOLEAN Started,Prepared;
    struct uartdm_mmio_port Port;
} EXT,*PEXT;
_Static_assert(sizeof(void *)==4,"ARM32 required");
_Static_assert(offsetof(DRIVER_OBJECT,MajorFunction)==0x38,"Unexpected ARM driver object ABI");
static NTSTATUS Complete(PIRP irp,NTSTATUS status,ULONG_PTR information) {
    irp->IoStatus.Status=status;irp->IoStatus.Information=information;
    IoCompleteRequest(irp,IO_NO_INCREMENT);return status;
}
static NTSTATUS Finish(PEXT x,PIRP irp,NTSTATUS status,ULONG_PTR information) {
    IoReleaseRemoveLock(&x->RemoveLock,irp);return Complete(irp,status,information);
}
static NTSTATUS Forward(PEXT x,PIRP irp,BOOLEAN power) {
    NTSTATUS status;IoSkipCurrentIrpStackLocation(irp);
    status=power?PoCallDriver(x->Lower,irp):IoCallDriver(x->Lower,irp);
    IoReleaseRemoveLock(&x->RemoveLock,irp);return status;
}
static NTSTATUS NTAPI Retain(PDEVICE_OBJECT device,PIRP irp,PVOID context) {
    (void)device;(void)irp;KeSetEvent((PKEVENT)context,IO_NO_INCREMENT,FALSE);
    return STATUS_MORE_PROCESSING_REQUIRED;
}
static NTSTATUS ForwardWait(PEXT x,PIRP irp) {
    KEVENT event;NTSTATUS status;
    KeInitializeEvent(&event,NotificationEvent,FALSE);
    IoCopyCurrentIrpStackLocationToNext(irp);
    IoSetCompletionRoutine(irp,Retain,&event,TRUE,TRUE,TRUE);
    status=IoCallDriver(x->Lower,irp);
    if(status==STATUS_PENDING) KeWaitForSingleObject(&event,Executive,KernelMode,FALSE,NULL);
    return irp->IoStatus.Status;
}
static void Disarm(PEXT x,BOOLEAN unmap) {
    ExAcquireFastMutex(&x->Mutex);x->Prepared=FALSE;
    if(unmap) {
        x->Started=FALSE;
        if(x->Mapping) { MmUnmapIoSpace(x->Mapping,LUMIA800_UART1DM_WINDOW);x->Mapping=NULL; }
    }
    ExReleaseFastMutex(&x->Mutex);
}
static NTSTATUS Start(PEXT x,PIO_STACK_LOCATION stack) {
    PCM_RESOURCE_LIST list=stack->Parameters.StartDevice.AllocatedResourcesTranslated;
    PHYSICAL_ADDRESS address;BOOLEAN found=FALSE;
    if(!list||list->Count>16) return STATUS_DEVICE_CONFIGURATION_ERROR;
    PCM_FULL_RESOURCE_DESCRIPTOR full=&list->List[0];
    for(ULONG i=0;i<list->Count;i++) {
        PCM_PARTIAL_RESOURCE_LIST partial=&full->PartialResourceList;
        if(partial->Count>64) return STATUS_DEVICE_CONFIGURATION_ERROR;
        for(ULONG j=0;j<partial->Count;j++) {
            PCM_PARTIAL_RESOURCE_DESCRIPTOR d=&partial->PartialDescriptors[j];
            if(d->Type==CmResourceTypeMemory&&d->u.Memory.Start.HighPart==0&&
               d->u.Memory.Start.LowPart==LUMIA800_UART1DM_PHYSICAL) {
                if(found||d->u.Memory.Length<LUMIA800_UART1DM_WINDOW) return STATUS_DEVICE_CONFIGURATION_ERROR;
                address=d->u.Memory.Start;found=TRUE;
            }
        }
        full=(PCM_FULL_RESOURCE_DESCRIPTOR)&partial->PartialDescriptors[partial->Count];
    }
    if(!found) return STATUS_DEVICE_CONFIGURATION_ERROR;
    ExAcquireFastMutex(&x->Mutex);
    if(x->Mapping) { ExReleaseFastMutex(&x->Mutex);return STATUS_INVALID_DEVICE_STATE; }
    x->Mapping=MmMapIoSpace(address,LUMIA800_UART1DM_WINDOW,MmNonCached);
    if(!x->Mapping) { ExReleaseFastMutex(&x->Mutex);return STATUS_INSUFFICIENT_RESOURCES; }
    if(uartdm_bind_mapped(&x->Port,x->Mapping,LUMIA800_UART1DM_WINDOW)!=UARTDM_OK) {
        MmUnmapIoSpace(x->Mapping,LUMIA800_UART1DM_WINDOW);x->Mapping=NULL;
        ExReleaseFastMutex(&x->Mutex);return STATUS_DEVICE_CONFIGURATION_ERROR;
    }
    x->Started=TRUE;x->Prepared=FALSE;ExReleaseFastMutex(&x->Mutex);
    NTSTATUS status=IoSetDeviceInterfaceState(&x->InterfaceName,TRUE);
    if(!NT_SUCCESS(status)) Disarm(x,TRUE);
    return status;
}
static NTSTATUS NTAPI Dispatch(PDEVICE_OBJECT device,PIRP irp) {
    PEXT x=(PEXT)device->DeviceExtension;PIO_STACK_LOCATION s=IoGetCurrentIrpStackLocation(irp);
    NTSTATUS status=IoAcquireRemoveLock(&x->RemoveLock,irp);ULONG_PTR information=0;
    if(!NT_SUCCESS(status)) return Complete(irp,status,0);
    if(s->MajorFunction==IRP_MJ_CREATE||s->MajorFunction==IRP_MJ_CLOSE||s->MajorFunction==IRP_MJ_CLEANUP)
        return Finish(x,irp,STATUS_SUCCESS,0);
    if(s->MajorFunction==IRP_MJ_WRITE) {
        ExAcquireFastMutex(&x->Mutex);
        if(!x->Started||!x->Prepared) status=STATUS_DEVICE_NOT_READY;
        else if(irp->Cancel) status=STATUS_CANCELLED;
        else {
            ULONG length=s->Parameters.Write.Length;uint32_t accepted=0;
            uint32_t result=uartdm_tx(&x->Port.io,(const uint8_t *)irp->AssociatedIrp.SystemBuffer,length,4096,&accepted);
            information=accepted;
            status=result==UARTDM_OK?STATUS_SUCCESS:result==UARTDM_TIMEOUT?STATUS_IO_TIMEOUT:STATUS_INVALID_PARAMETER;
            if(result==UARTDM_TIMEOUT)x->Prepared=FALSE;
        }
        ExReleaseFastMutex(&x->Mutex);return Finish(x,irp,status,information);
    }
    if(s->MajorFunction!=IRP_MJ_DEVICE_CONTROL) return Finish(x,irp,STATUS_INVALID_DEVICE_REQUEST,0);
    ExAcquireFastMutex(&x->Mutex);
    if(s->Parameters.DeviceIoControl.IoControlCode==IOCTL_L800_STATUS) {
        if(s->Parameters.DeviceIoControl.OutputBufferLength<sizeof(L800_STATUS)||!irp->AssociatedIrp.SystemBuffer) status=STATUS_BUFFER_TOO_SMALL;
        else {
            L800_STATUS *out=(L800_STATUS *)irp->AssociatedIrp.SystemBuffer;
            out->Version=1;out->Started=x->Started;out->Prepared=x->Prepared;
            out->PhysicalBase=LUMIA800_UART1DM_PHYSICAL;out->WindowBytes=LUMIA800_UART1DM_WINDOW;
            information=sizeof(*out);status=STATUS_SUCCESS;
        }
    } else if(s->Parameters.DeviceIoControl.IoControlCode==IOCTL_L800_PREPARE) {
        if(irp->RequestorMode!=KernelMode) status=STATUS_ACCESS_DENIED;
        else if(!x->Started||!x->Mapping) status=STATUS_DEVICE_NOT_READY;
        else if(s->Parameters.DeviceIoControl.InputBufferLength!=sizeof(L800_PREPARE)||!irp->AssociatedIrp.SystemBuffer) status=STATUS_INVALID_PARAMETER;
        else {
            L800_PREPARE *in=(L800_PREPARE *)irp->AssociatedIrp.SystemBuffer;
            x->Prepared=FALSE;
            if(in->Version!=1||in->Profile!=1||in->VerifiedPreparation!=7) status=STATUS_INVALID_PARAMETER;
            else if((x->Port.io.read32(x->Port.io.context,4)&0x3f)!=0x34||
                    !(x->Port.io.read32(x->Port.io.context,8)&0xc)) status=STATUS_DEVICE_NOT_READY;
            else { x->Prepared=TRUE;status=STATUS_SUCCESS; }
        }
    } else status=STATUS_INVALID_DEVICE_REQUEST;
    ExReleaseFastMutex(&x->Mutex);return Finish(x,irp,status,information);
}
static NTSTATUS NTAPI Pnp(PDEVICE_OBJECT device,PIRP irp) {
    PEXT x=(PEXT)device->DeviceExtension;PIO_STACK_LOCATION s=IoGetCurrentIrpStackLocation(irp);
    NTSTATUS status=IoAcquireRemoveLock(&x->RemoveLock,irp);
    if(!NT_SUCCESS(status)) return Complete(irp,status,0);
    if(s->MinorFunction==IRP_MN_START_DEVICE) {
        status=ForwardWait(x,irp);if(NT_SUCCESS(status))status=Start(x,s);
        return Finish(x,irp,status,0);
    }
    if(s->MinorFunction==IRP_MN_STOP_DEVICE||s->MinorFunction==IRP_MN_SURPRISE_REMOVAL) {
        IoSetDeviceInterfaceState(&x->InterfaceName,FALSE);Disarm(x,TRUE);
    }
    if(s->MinorFunction==IRP_MN_REMOVE_DEVICE) {
        PDEVICE_OBJECT lower=x->Lower;
        IoSetDeviceInterfaceState(&x->InterfaceName,FALSE);Disarm(x,TRUE);
        IoReleaseRemoveLockAndWait(&x->RemoveLock,irp);
        RtlFreeUnicodeString(&x->InterfaceName);
        IoSkipCurrentIrpStackLocation(irp);status=IoCallDriver(lower,irp);
        IoDetachDevice(lower);IoDeleteDevice(device);return status;
    }
    return Forward(x,irp,FALSE);
}
static NTSTATUS NTAPI Power(PDEVICE_OBJECT device,PIRP irp) {
    PEXT x=(PEXT)device->DeviceExtension;PIO_STACK_LOCATION s=IoGetCurrentIrpStackLocation(irp);
    NTSTATUS status=IoAcquireRemoveLock(&x->RemoveLock,irp);
    if(!NT_SUCCESS(status))return Complete(irp,status,0);
    PoStartNextPowerIrp(irp);
    if(s->MinorFunction==IRP_MN_SET_POWER&&s->Parameters.Power.Type==DevicePowerState&&s->Parameters.Power.State.DeviceState!=PowerDeviceD0)Disarm(x,FALSE);
    return Forward(x,irp,TRUE);
}
static NTSTATUS NTAPI AddDevice(PDRIVER_OBJECT driver,PDEVICE_OBJECT pdo) {
    PDEVICE_OBJECT device=NULL;NTSTATUS status=IoCreateDevice(driver,sizeof(EXT),NULL,FILE_DEVICE_UNKNOWN,FILE_DEVICE_SECURE_OPEN,FALSE,&device);
    if(!NT_SUCCESS(status))return status;
    PEXT x=(PEXT)device->DeviceExtension;x->Self=device;
    IoInitializeRemoveLock(&x->RemoveLock,'U08L',0,0);ExInitializeFastMutex(&x->Mutex);
    x->Lower=IoAttachDeviceToDeviceStack(device,pdo);
    if(!x->Lower){IoDeleteDevice(device);return STATUS_NO_SUCH_DEVICE;}
    status=IoRegisterDeviceInterface(pdo,&InterfaceGuid,NULL,&x->InterfaceName);
    if(!NT_SUCCESS(status)){IoDetachDevice(x->Lower);IoDeleteDevice(device);return status;}
    device->Flags|=DO_BUFFERED_IO|DO_POWER_PAGABLE;device->Flags&=~DO_DEVICE_INITIALIZING;
    return STATUS_SUCCESS;
}
static void NTAPI Unload(PDRIVER_OBJECT driver){(void)driver;}
NTSTATUS NTAPI DriverEntry(PDRIVER_OBJECT driver,PUNICODE_STRING registry) {
    (void)registry;
    for(ULONG i=0;i<=IRP_MJ_MAXIMUM_FUNCTION;i++)driver->MajorFunction[i]=Dispatch;
    driver->MajorFunction[IRP_MJ_PNP]=Pnp;driver->MajorFunction[IRP_MJ_POWER]=Power;
    driver->DriverExtension->AddDevice=AddDevice;driver->DriverUnload=Unload;
    return STATUS_SUCCESS;
}
/* Read-only ABI metadata for cross-checking the compiled public WDK layouts. */
__declspec(dllexport) const ULONG L800Abi[]={sizeof(DRIVER_OBJECT),sizeof(DEVICE_OBJECT),sizeof(IRP),sizeof(IO_STACK_LOCATION),sizeof(EXT),
 offsetof(DEVICE_OBJECT,DeviceExtension),offsetof(DRIVER_OBJECT,DriverExtension),offsetof(DRIVER_EXTENSION,AddDevice),
 offsetof(IRP,IoStatus),offsetof(IRP,Tail.Overlay.CurrentStackLocation),offsetof(IRP,AssociatedIrp.SystemBuffer),offsetof(IRP,RequestorMode),offsetof(IRP,Cancel),
 offsetof(IO_STACK_LOCATION,Parameters),offsetof(IO_STACK_LOCATION,Parameters.DeviceIoControl.IoControlCode),offsetof(IO_STACK_LOCATION,Parameters.DeviceIoControl.InputBufferLength),offsetof(IO_STACK_LOCATION,Parameters.DeviceIoControl.OutputBufferLength),
 offsetof(EXT,Port),offsetof(EXT,Started),offsetof(EXT,Prepared),offsetof(EXT,Mapping),offsetof(EXT,Lower),offsetof(EXT,InterfaceName),offsetof(EXT,RemoveLock),
 sizeof(CM_RESOURCE_LIST),offsetof(CM_RESOURCE_LIST,List[0].PartialResourceList),sizeof(CM_PARTIAL_RESOURCE_DESCRIPTOR),offsetof(CM_PARTIAL_RESOURCE_DESCRIPTOR,u.Memory.Start),offsetof(CM_PARTIAL_RESOURCE_DESCRIPTOR,u.Memory.Length)};
