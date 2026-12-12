.syntax unified
.thumb
.section .text
.org 0x18
b.w handler
.org 0x100
handler:
ldr r0, =0x0200200c
ldr r1, [r0]
ldr r2, =0x30000
str r1, [r2]
ldr r0, =0x0010845c
movs r2, #0
str r2, [r0]
ldr r0, =0x0010843c
str r2, [r0]
ldr r0, =0x02002010
str r1, [r0]
subs pc, lr, #4
