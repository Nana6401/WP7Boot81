#include "../outputs/driver-port/uart/uartdm_tx.h"
int uart_dll_entry(void *a,unsigned long b,void *c){(void)a;(void)b;(void)c;return 1;}
__declspec(dllexport) uint32_t transmit(const struct uartdm_io *a,const uint8_t *b,uint32_t c,uint32_t d,uint32_t *e){return uartdm_tx(a,b,c,d,e);}

#include "../outputs/driver-port/uart/uartdm_mmio.h"
__declspec(dllexport) uint32_t bind_port(struct uartdm_mmio_port *p,volatile void *m,uint32_t n){return uartdm_bind_mapped(p,m,n);}
