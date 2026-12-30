.psx
.open "SLPS_003.93", 0x8000F800

; One-byte name entry, English build only, applied after vwf.asm. The entry loop at 800291FC serves the name
; (mode 0(sp+C8)) and the birthday. The birthday keeps the original two-byte logic. In name mode s5 (and
; gp+7A8) is the field, 0 surname or 1 given name, instead of a cell 0..8, and each field holds 8 letters.
; Buffers: surname sp+90, given name sp+A0. tools/english.py writes the key tables.

.definelabel advance_table, 0x80093200     ; written by tools/layout.py, see vwf.asm

; Save and load slots: the original puts the names side by side, 50 px apart, too close for eight letters (56 px)
; each. Stack them instead: the given name keeps the original row, above the panel's rule, and the surname goes on
; the row over it. Words 0 and 1 of the three 7-word rows at 8006CE6C (x) and 8006CEC0 (y).
.org 0x8006CE6C             ; 6 px right of the original: the portrait reaches into the upper row
    .word 96, 96
.org 0x8006CE88
    .word 65, 65
.org 0x8006CEA4
    .word 96, 96
.org 0x8006CEC0
    .word 60, 75
.org 0x8006CEDC
    .word 116, 131
.org 0x8006CEF8
    .word 172, 187

; Blood type entry: move the four blood-type cells (A, B, O, AB) from block 2 to block 0 where the English
; uppercase letters and AB live, and start the blood-type cursor on block 0 instead of block 2.
.org 0x80012EC0
    .word 0, 0, 0, 0        ; A
    .word 0, 0, 1, 0        ; B
    .word 0, 0, 4, 2        ; O
    .word 0, 0, 1, 5        ; AB
.org 0x80028AD4
    sw zero, 0x1C(sp)

.org 0x80028D40
    ori v0, zero, 1         ; first entry: the cursor is in the given name, after the default
.org 0x80029378
    j name_init
    nop
.org 0x80029530
    j name_confirm
    nop
.org 0x800296E0
    j name_delete
    nop
; A name is valid when it is not empty (the original read two-byte pairs and refused a single letter).
.org 0x8002A31C
    lbu v0, 0(a0)
    nop
    jr ra
    sltu v0, zero, v0

.org 0x80093300
.area 0x200
name_x:                     ; s5 = field -> a1 = cursor x, a2 = cursor y
    sll t0, s5, 4
    addu t0, sp, t0
    addiu t0, t0, 0x90
    beqz s5, @@next
    ori a1, zero, 129
    ori a1, zero, 208
@@next:
    lbu t1, 0(t0)
    addiu t0, t0, 1
    beqz t1, @@done
    sltiu t2, t1, 0x80
    beqz t2, @@next
    addiu a1, a1, 6         ; a byte of a two-byte letter from an old name
    lui t2, hi(advance_table)
    addu t2, t2, t1
    lbu t2, lo(advance_table)(t2)
    addiu a1, a1, -6
    j @@next
    addu a1, a1, t2
@@done:
    jr ra
    ori a2, zero, 0x56

name_init:
    lw s5, 0x7A8(gp)
    lui s0, 0x800D
    jal name_x
    addiu s0, s0, 0xB4
    j 0x80029440
    nop

name_confirm:               ; s0 = address of the key's string pointer
    lw t0, 0xC8(sp)
    lw a0, 0(s0)
    bnez t0, @@birthday
    nop
    lbu t1, 0(a0)
    ori t2, zero, 0x20
    bne t1, t2, @@arrow     ; every name letter has a leading space; digits and "AB" do not
    nop
    lbu t1, 1(a0)
    nop
    j @@letter
    nop
@@arrow:
    ori t2, zero, 0x81
    bne t1, t2, @@refuse    ; the only non-letter key a name takes is the arrow, 81A8
    nop
    lbu t1, 1(a0)
    ori t2, zero, 0xA8
    bne t1, t2, @@refuse
    lbu t1, 0x90(sp)
    bnez s5, @@refuse
    nop
    beqz t1, @@refuse
    nop
    j @@typed
    ori s5, zero, 1
@@letter:
    sll t3, s5, 4
    addu t3, sp, t3
    addiu t3, t3, 0x90
    move t4, zero
@@length:
    lbu t5, 0(t3)
    nop
    beqz t5, @@end
    nop
    addiu t3, t3, 1
    j @@length
    addiu t4, t4, 1
@@end:
    sltiu t5, t4, 8
    bnez t5, @@store
    nop
    bnez s5, @@refuse       ; a full surname carries on into the given name
    nop
    j @@letter
    ori s5, zero, 1
@@store:
    sb t1, 0(t3)
    sb zero, 1(t3)
@@typed:
    jal 0x80027CE0          ; key sound
    ori a0, zero, 2
    jal name_x
    nop
    lui a0, 0x800D
    lw a0, 0xB4(a0)
    nop
    jal 0x8002B674
    addiu a1, a1, -0xA0
    j 0x800295E0            ; key animation and redraw; the loop then adds 1 to s5
    addiu s5, s5, -1
@@refuse:
    j 0x800296C8            ; error sound
    nop
@@birthday:
    lui a1, 0x800B
    addiu a1, a1, -0x225C
    jal 0x8006801C
    ori a2, zero, 2
    j 0x80029544
    nop

name_delete:
    lw t0, 0xC8(sp)
    nop
    bnez t0, @@birthday
    sll t3, s5, 4
    addu t3, sp, t3
    addiu t3, t3, 0x90
    move t4, zero           ; start of the last letter
@@next:
    lbu t5, 0(t3)
    nop
    beqz t5, @@end
    sltiu t6, t5, 0x80
    move t4, t3
    bnez t6, @@next
    addiu t3, t3, 1
    j @@next
    addiu t3, t3, 1
@@end:
    beqz t4, @@empty
    nop
    j @@moved
    sb zero, 0(t4)
@@empty:
    move s5, zero           ; an empty given name steps back to the surname
@@moved:
    jal name_x
    nop
    lui a0, 0x800D
    lw a0, 0xB4(a0)
    nop
    jal 0x8002B674
    addiu a1, a1, -0xA0
    j 0x80029784            ; redraw both names
    nop
@@birthday:
    addiu s5, s5, -1
    bltz s5, @@out
    nop
    j 0x80029700
    nop
@@out:
    j 0x800296EC
    nop
.endarea
.close
