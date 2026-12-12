.syntax unified
.text
.thumb
.org 0x18
b.w handler
.org 0x40
.thumb_func
handler:
 push {r0-r3}
 movw r0,#0x2000
 movt r0,#0x0200
 ldr r1,[r0,#0xc]
 movw r2,#0
 movt r2,#3
 str r1,[r2]
 movw r2,#0xa004
 movt r2,#0x0208
 movw r3,#1000
 str r3,[r2]
 str r1,[r0,#0x10]
 pop {r0-r3}
 subs pc,lr,#4
