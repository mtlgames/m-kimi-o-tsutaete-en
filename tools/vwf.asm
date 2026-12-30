.psx
.open "SLPS_003.93", 0x8000F800

; Proportional half-width text. Applied after english.asm, English build only.
; draw_string keeps its 6x11 sprite cells; only the pen advance changes. tools/layout.py
; left-justifies the bitmaps and fills advance_table with the matching widths.

; Glyph already in the 32-entry ring: v1 = its descriptor, a0 = pen after a 6 px advance.
.org 0x8003082C
    j vwf_hit
    addiu s3, s3, 0xC
; Glyph just uploaded: a0 = advance. The delay slot is the original instruction.
.org 0x80030978
    j vwf_miss
.org 0x800306D8
    ori a0, zero, 3        ; ASCII space

; More letters fit in each box, so give each window more glyph descriptors.
.org 0x8001C824
    ori a2, zero, 240      ; dialogue 3 x 56, choices 4 x 56 with spaces undrawn
.org 0x80024CE8
    ori a2, zero, 480      ; diary spread

; The diary forced a break after 9 x 2 bytes. Prewrapped entries stay as wrapped, while unwrapped player replies
; logged into System -> Diary are word-wrapped to the 112 px left page width in diary_wrap below.
.org 0x800ADBCC
    .halfword 24
.org 0x800259E4
    j diary_wrap
    nop

; "10/ 6 (Sun)": three letters need the room of the old day sign, see panel() in gfx_rows.py.
.org 0x8006854C
    .word 73               ; daily screen: weekday x, was 79
.org 0x80024FF0
    addiu a1, s1, 0x35     ; diary screen: day x, was 0x38 (now as on the daily screen)
.org 0x80025020
    addiu a1, s1, 0x4B     ; diary screen: weekday x, was 0x50 (s1 is 4 px left of the daily screen's origin)

; Month and day of the daily screen are printed "%6d": the padding must keep its 6 px.
.org 0x80017258
    jal pad_number

.org 0x80093100
.area 0x100
pad_number:                ; a0 = window, a1 = text; the pen skips the leading spaces
    lhu v1, 0x18(a0)
    ori t0, zero, 0x20
@@pad:
    lbu v0, 0(a1)
    nop
    bne v0, t0, @@draw
    nop
    addiu a1, a1, 1
    j @@pad
    addiu v1, v1, 6
@@draw:
    j 0x80030518
    sh v1, 0x18(a0)
vwf_hit:
    lbu v0, 6(v1)
    lh v1, 0x3A(s0)
    nop
    bne v0, v1, @@full
    sltiu v0, s1, 0x80
    beqz v0, @@done        ; half-width kana keep the 6 px cell
    lui v0, hi(advance_table)
    addu v0, v0, s1
    lbu v0, lo(advance_table)(v0)
    addiu a0, a0, -6
    addu a0, a0, v0
@@done:
    j 0x80030A74
    sh a0, 0x18(s0)
@@full:
    lhu v0, 0x38(s0)
    nop
    addu v0, a0, v0
    j 0x80030A74
    sh v0, 0x18(s0)
vwf_miss:
    lh v1, 0x3A(s0)
    sltiu v0, s1, 0x80
    bne a0, v1, @@back
    nop
    beqz v0, @@back
    lui v0, hi(advance_table)
    addu v0, v0, s1
    lbu a0, lo(advance_table)(v0)
@@back:
    lhu v1, 0x18(s0)
    j 0x80030980
    lh v0, 0x3C(s0)
.endarea

.definelabel advance_table, 0x80093200     ; 128 bytes, written by layout.justify()

.org 0x80093500
.area 0x100
diary_wrap:                 ; s0 = next src byte, s1 = bytes in 0x800AFB7C (0..48)
    beqz s1, @@cont
    lui t0, 0x800B
    addiu t0, t0, -0x484    ; line buffer 0x800AFB7C
    move t1, zero           ; i = 0
    move t2, zero           ; pixel width
    move a3, zero           ; last space index (> 0)
@@loop:
    addu v0, t0, t1
    lbu a0, 0(v0)
    ori v1, zero, 0x20
    bne a0, v1, @@notsp
    sltiu v1, a0, 0x80
    move a3, t1
@@notsp:
    beqz v1, @@wide
    lui v0, hi(advance_table)
    addu v0, v0, a0
    lbu a1, lo(advance_table)(v0)
    j @@add
    nop
@@wide:
    ori a1, zero, 6         ; 6 px per byte of 2-byte Shift-JIS
@@add:
    addu t2, t2, a1
    addiu t1, t1, 1
    bne t1, s1, @@loop
    nop
    sltiu v0, t2, 113       ; <= 112 px fits one diary leaf (x=32..144 before spine)
    beqz v0, @@wrap
    sltiu v0, s1, 48
    bnez v0, @@cont
    nop
@@wrap:
    beqz a3, @@hard
    nop
    subu v0, s1, a3
    addiu v0, v0, -1        ; rewind past the partial word, dropping the space at a3
    subu s0, s0, v0
    j 0x800259F8
    move s1, a3
@@hard:
    addiu s0, s0, -1
    j 0x800259F8
    addiu s1, s1, -1
@@cont:
    j 0x800258EC
    nop
.endarea
.close
