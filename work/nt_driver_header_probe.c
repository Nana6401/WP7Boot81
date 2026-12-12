#define _ARM_ 1
#define _KERNEL_MODE 1
#define NTDDI_VERSION 0x06020000
#include <ntddk.h>
#include <stddef.h>
_Static_assert(sizeof(void *)==4,"ARM32 required");
_Static_assert(offsetof(DRIVER_OBJECT,MajorFunction)==0x38,"Driver object ABI");
NTSTATUS NTAPI DriverEntry(PDRIVER_OBJECT driver,PUNICODE_STRING path){(void)driver;(void)path;return STATUS_NOT_SUPPORTED;}
