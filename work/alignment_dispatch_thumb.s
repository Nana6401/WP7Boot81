.syntax unified
.text
.thumb
.org 0x10
b.w handler
.org 0x40
.thumb_func
handler:
 push {r0,r1}
 movw r0,#0
 movt r0,#3
 mrc p15,0,r1,c5,c0,0
 str r1,[r0]
 mrc p15,0,r1,c6,c0,0
 str r1,[r0,#4]
 ldr r1,[r0,#8]
 add r1,r1,#1
 str r1,[r0,#8]
 pop {r0,r1}
 add lr,lr,#4
 subs pc,lr,#8
