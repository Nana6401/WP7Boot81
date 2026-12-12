#ifndef UARTDM_TX_H
#define UARTDM_TX_H
#include <stdint.h>
#define UARTDM_TX_MAX_BYTES 4096u
enum uartdm_result { UARTDM_OK=0, UARTDM_INVALID=1, UARTDM_TIMEOUT=2 };
/* Offsets, not physical addresses. Caller owns an initialized UARTDM-v1 port.
 * Callbacks supply ordered MMIO and a platform memory barrier. No clocks,
 * pin mux, interrupts, DMA, or Windows driver registration are performed. */
struct uartdm_io {
    void *context;
    uint32_t (*read32)(void *,uint32_t offset);
    void (*write32)(void *,uint32_t offset,uint32_t value);
    void (*barrier)(void *);
};
/* accepted counts bytes enqueued into FIFO, not bytes observed on the wire.
 * A timeout after partial enqueue requires caller recovery before retrying.
 * poll_budget bounds all polling iterations across the complete transfer. */
uint32_t uartdm_tx(const struct uartdm_io *,const uint8_t *,uint32_t length,
                   uint32_t poll_budget,uint32_t *accepted);
#endif
