from pathlib import Path
out=Path('outputs/driver-port/uart')
(out/'lumia800_uart_profile.h').write_text('''#ifndef LUMIA800_UART_PROFILE_H
#define LUMIA800_UART_PROFILE_H
/* ROM-derived names/resources, not a live hardware measurement.
 * DALSYSDRIVERS.dll mapping record RVA 0x8060, UART1DM.
 * Hardware revision, clock/pin setup and actual ownership still require proof. */
#define LUMIA800_UART1DM_PHYSICAL 0xa3300000u
#define LUMIA800_UART1DM_WINDOW 0x100u
#define LUMIA800_UART1DM_DAL_DEVICE_ID 0x02000081u
#endif
''')
(out/'uartdm_mmio.h').write_text('''#ifndef UARTDM_MMIO_H
#define UARTDM_MMIO_H
#include "uartdm_tx.h"
struct uartdm_mmio_port {
    volatile uint32_t *registers;
    uint32_t mapped_bytes;
    struct uartdm_io io;
};
/* Caller supplies an exclusively owned, uncached mapped resource with clocks
 * and pins already configured. This routine does not map physical memory. */
uint32_t uartdm_bind_mapped(struct uartdm_mmio_port *,volatile void *,uint32_t);
#endif
''')
(out/'uartdm_mmio.c').write_text('''#include "uartdm_mmio.h"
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
''')
p=Path('work/uart_host_exports.c');s=p.read_text();s+='''\n#include "../outputs/driver-port/uart/uartdm_mmio.h"
__declspec(dllexport) uint32_t bind_port(struct uartdm_mmio_port *p,volatile void *m,uint32_t n){return uartdm_bind_mapped(p,m,n);}
''';p.write_text(s)
