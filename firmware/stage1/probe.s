.syntax unified
.thumb
// No extra stack or changes to startup for native requests.
ldrb r2,[r0]
cmp r2,#0x86
bne native
ldrb r2,[r0,#1]
cmp r2,#0x54
bne native
ldrb r2,[r0,#2]
cmp r2,#0x53
bne native
ldrb r2,[r0,#3]
cmp r2,#3
bne native
push {r4,r5,r6,lr}
mov r4,r0
mov r5,r1
ldrb r2,[r4,#4]
cmp r2,#0
beq ok
cmp r2,#1
bne unknown
ldrb r0,[r4,#5]
cmp r0,#116
bhs bounds
ldrb r1,[r4,#6]
ldrb r2,[r4,#7]
ldrb r3,[r4,#8]
cmp r1,#32
bhi bounds
cmp r2,#32
bhi bounds
cmp r3,#32
bhi bounds
bl 0x08004a04
bl 0x080052e8
ok:
movs r6,#0
b reply
unknown:
movs r6,#1
b reply
bounds:
movs r6,#2
reply:
movs r0,#0x86
strb r0,[r5]
movs r0,#0x54
strb r0,[r5,#1]
movs r0,#0x53
strb r0,[r5,#2]
movs r0,#3
strb r0,[r5,#3]
strb r6,[r5,#4]
movs r0,#116
strb r0,[r5,#5]
movs r0,#32
strb r0,[r5,#6]
movs r0,#0
pop {r4,r5,r6,pc}
native:
ldr r2, native_address
bx r2
.align 2
native_address: .word 0x08004ff5
