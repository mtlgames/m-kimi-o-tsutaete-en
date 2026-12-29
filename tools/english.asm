.psx
.open "SLPS_003.93", 0x8000F800

; show_dialogue saves ra on entry. Both loops already have the byte in v1.
.org 0x8001C9BC
    jal copy_glyph
    nop
    j 0x8001C9E0
    sb zero, 0(s1)
.org 0x8001CB20
    jal copy_glyph
    nop
    j 0x8001CA4C
    nop

; Each half-width cache miss still consumes 16x12 texture pixels.
; Double dialogue to 15x8 glyph slots, below the separate choice region.
.org 0x8001EAEC
    ori v0, zero, 96
; 4 choices x 40 or 3 dialogue lines x 40, independent of texture size. vwf.asm sets its own for more letters.
.ifndef PROPORTIONAL
.org 0x8001C824
    ori a2, zero, 160
.endif
; Three card lines, job details including weekend note, entry prompt.
.org 0x80022FC0
    ori a2, zero, 72
.org 0x800180FC
    ori a2, zero, 52
.org 0x800290FC
    ori a2, zero, 64
; Two diary leaves, each 8 x 18, plus the date.
.ifndef PROPORTIONAL
.org 0x80024CE8
    ori a2, zero, 320
.endif
; Diary splits at an existing BYTE limit. Count one byte per iteration.
.org 0x800259A8
    move s1, v1
.org 0x800259C8
    j 0x800259E0
    nop

; Literal slash uses DEL on disc so it never starts a command or macro. Only this word is replaced: the delay slot
; stays `ori v0, zero, 0x2F`, which the branch at 8003061C lands on. literal_slash does the replaced andi itself.
.org 0x80030638
    j literal_slash

; Don't space-pad a variable length surname.
.org 0x800ADAB0
    .ascii "%s"
    .byte 0

; The action caption has an X per item, 200 for every Japanese one: they start near the middle of the bar. The English
; ones are centred on x216 (tests/test_english.py holds them to it). The marker build needs the whole bar.
.org 0x800684E8
.ifdef PROPORTIONAL
    .word 175, 204, 197, 185, 197, 205, 201
.else
    .word 138, 138, 138, 138, 138, 138, 138
.endif

; The font's only double quote is a closing one: straight marks read right at both ends of a quoted choice.
.org 0x8006DE24 + (0x22 - 0x21) * 11
    .byte 0x50,0x50,0x50,0,0,0,0,0,0,0,0
; JIS Roman yen and overline -> ASCII backslash and tilde.
.org 0x8006DE24 + (0x5C - 0x21) * 11
    .byte 0,0x80,0x80,0x40,0x40,0x20,0x10,0x10,8,8,0
.org 0x8006DE24 + (0x7E - 0x21) * 11
    .byte 0,0,0,0,0x48,0xA8,0x90,0,0,0,0

; Reserved tail of JIS level 2 (the English encoder emits no such kanji).
.org 0x80093000
.area 0x100
copy_glyph:
    sb v1, 0(s1)
    addiu s0, s0, 1
    addiu s1, s1, 1
    addiu v0, v1, -0x81
    sltiu v0, v0, 0x1F
    bnez v0, trail
    addiu v0, v1, -0xE0
    sltiu v0, v0, 0x1D
    beqz v0, copied
    nop
trail:
    lbu v0, 0(s0)
    addiu s0, s0, 1
    sb v0, 0(s1)
    addiu s1, s1, 1
copied:
    jr ra
    nop
literal_slash:
    andi v1, a1, 0xFFFF
    ori v0, zero, 0x7F
    bne v1, v0, normal
    ori v0, zero, 0x2F
    j 0x80030658
    move a1, v0
normal:
    j 0x80030640
    nop
.endarea
.close
