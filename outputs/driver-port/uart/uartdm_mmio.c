#include "uartdm_mmio.h"
#include <stddef.h>
static void ordered(void *unused) {
    (void)unused;
#if defined(__arm__)
    __asm__ volatile("dmb sy" ::: "memory");
#else
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
#endif
}
static uint32_t read32(void *context,uint32_t offset) {
    struct uartdm_mmio_port *port=(struct uartdm_mmio_port *)context;
    ordered(port);
    uint32_t value=port->registers[offset/4];
    ordered(port);
    return value;
}
static void write32(void *context,uint32_t offset,uint32_t value) {
    struct uartdm_mmio_port *port=(struct uartdm_mmio_port *)context;
    ordered(port);port->registers[offset/4]=value;ordered(port);
}
uint32_t uartdm_bind_mapped(struct uartdm_mmio_port *port,volatile void *mapped,uint32_t bytes) {
    if(!port||!mapped||((uintptr_t)mapped&3)||bytes<0x74||bytes>4096||(bytes&3)||
       (uintptr_t)mapped>UINTPTR_MAX-bytes) return UARTDM_INVALID;
    port->registers=(volatile uint32_t *)mapped;port->mapped_bytes=bytes;
    port->io.context=port;port->io.read32=read32;port->io.write32=write32;port->io.barrier=ordered;
    return UARTDM_OK;
}
