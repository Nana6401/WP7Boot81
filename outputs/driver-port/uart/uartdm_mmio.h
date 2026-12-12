#ifndef UARTDM_MMIO_H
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
