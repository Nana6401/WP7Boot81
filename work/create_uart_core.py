from pathlib import Path
root=Path.cwd();out=root/'outputs/driver-port/uart';out.mkdir(parents=True,exist_ok=True)
license=(root/'work/lk_umia/platform/msm_shared/uart_dm.c').read_text().split('*/',1)[0]+'*/\n'
(out/'LICENSE-CodeAurora.txt').write_text(license)
(out/'uartdm_tx.h').write_text('''#ifndef UARTDM_TX_H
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
''')
(out/'uartdm_tx.c').write_text(license+'''/* Bounded, allocation-free rewrite of the UARTDM-v1 transmit sequence.
 * Reference: Code Aurora LK uart_dm.c and uart_dm.h. No physical base assumed.
 */
#include "uartdm_tx.h"
#define STATUS 0x08u
#define COMMAND 0x10u
#define INTERRUPT_STATUS 0x14u
#define TX_COUNT 0x40u
#define TX_FIFO 0x70u
#define TX_READY (1u<<2)
#define TX_EMPTY (1u<<3)
#define TX_COMPLETE_IRQ (1u<<7)
#define RESET_TX_READY_IRQ 0x300u
static uint32_t wait_empty(const struct uartdm_io *io,uint32_t *budget) {
    while(*budget) {
        --*budget;
        if(io->read32(io->context,STATUS)&TX_EMPTY) return 1;
        if(io->read32(io->context,INTERRUPT_STATUS)&TX_COMPLETE_IRQ) return 1;
    }
    return 0;
}
static uint32_t wait_ready(const struct uartdm_io *io,uint32_t *budget) {
    while(*budget) {
        --*budget;
        if(io->read32(io->context,STATUS)&TX_READY) return 1;
    }
    return 0;
}
uint32_t uartdm_tx(const struct uartdm_io *io,const uint8_t *data,uint32_t length,
                   uint32_t budget,uint32_t *accepted) {
    if(accepted) *accepted=0;
    if(!accepted||!io||!io->read32||!io->write32||!io->barrier||
       length>UARTDM_TX_MAX_BYTES||(length&&(!data||!budget))) return UARTDM_INVALID;
    if(!length) return UARTDM_OK;
    if(!wait_empty(io,&budget)) return UARTDM_TIMEOUT;
    io->write32(io->context,TX_COUNT,length);
    io->write32(io->context,COMMAND,RESET_TX_READY_IRQ);
    io->barrier(io->context);
    while(*accepted<length) {
        if(!wait_ready(io,&budget)) return UARTDM_TIMEOUT;
        uint32_t count=length-*accepted,word=0;
        if(count>4) count=4;
        for(uint32_t j=0;j<count;j++) word|=(uint32_t)data[*accepted+j]<<(j*8);
        io->write32(io->context,TX_FIFO,word);
        io->barrier(io->context);
        *accepted+=count;
    }
    return UARTDM_OK;
}
''')
(root/'work/uart_host_exports.c').write_text('''#include "../outputs/driver-port/uart/uartdm_tx.h"
int uart_dll_entry(void *a,unsigned long b,void *c){(void)a;(void)b;(void)c;return 1;}
__declspec(dllexport) uint32_t transmit(const struct uartdm_io *a,const uint8_t *b,uint32_t c,uint32_t d,uint32_t *e){return uartdm_tx(a,b,c,d,e);}
''')
