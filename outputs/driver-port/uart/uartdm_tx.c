/* Copyright (c) 2010, Code Aurora Forum. All rights reserved.

 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions are
 * met:
 *   * Redistributions of source code must retain the above copyright
 *     notice, this list of conditions and the following disclaimer.
 *   * Redistributions in binary form must reproduce the above
 *     copyright notice, this list of conditions and the following
 *     disclaimer in the documentation and/or other materials provided
 *     with the distribution.
 *   * Neither the name of Code Aurora Forum, Inc. nor the names of its
 *     contributors may be used to endorse or promote products derived
 *     from this software without specific prior written permission.
 *
 * THIS SOFTWARE IS PROVIDED "AS IS" AND ANY EXPRESS OR IMPLIED
 * WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF
 * MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NON-INFRINGEMENT
 * ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS
 * BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
 * CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
 * SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR
 * BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY,
 * WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE
 * OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN
 * IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
 */
/* Bounded, allocation-free rewrite of the UARTDM-v1 transmit sequence.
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
