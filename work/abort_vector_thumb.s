.syntax unified
.text
.thumb
.org 0x10
b.w handler
.org 0x40
.thumb_func
handler:
 push {r0,r1}
 movw r0,#0x20
 movt r0,#4
 movw r1,#0xc02
 movt r1,#0x80
 str r1,[r0]
 dsb sy
 mov r1,#0
 mcr p15,0,r1,c8,c7,0
 isb sy
 pop {r0,r1}
 subs pc,lr,#8
