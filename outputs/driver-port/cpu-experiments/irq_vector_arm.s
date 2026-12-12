.syntax unified
.text
.arm
.org 0x18
b handler
.org 0x40
handler:
 push {r0,r1}
 movw r0,#0
 movt r0,#3
 ldr r1,[r0]
 add r1,r1,#1
 str r1,[r0]
 pop {r0,r1}
 subs pc,lr,#4
