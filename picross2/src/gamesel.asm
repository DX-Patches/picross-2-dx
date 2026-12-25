INCLUDE "common.inc"

SECTION "game select sides", ROMX[$7E40], BANK[DX_GAMESEL_BANK]

; Game Select scrolls between Mario's side (SCX 160) and Wario's (SCX 0). Map columns 0-7 show one side or the other
; (the game redraws them while they're off screen, SCX 64-95), so their attributes switch sides at SCX 80, a row at a
; time while there's time.
GsSides::
    ldh a, [rSCX]
    cp 80
    ld a, 2
    jr c, .side
    dec a
.side:
    ld b, a
    ldh a, [hGsSide]
    cp b
    jr z, .row
    ld a, b
    ldh [hGsSide], a
    xor a
    ldh [hGsRow], a
.row:
    ldh a, [hGsRow]
    cp 18
    ret nc
    call GsLinesLeft
    cp 4
    ret c

    ; HL = $9800 + row * 32, DE = GsCols + (side - 1) * 144 + row * 8
    ldh a, [hGsRow]
    ld l, a
    ld h, 0
    add hl, hl
    add hl, hl
    add hl, hl
    ld e, l
    ld d, h
    add hl, hl
    add hl, hl
    ld a, h
    add $98
    ld h, a
    ldh a, [hGsSide]
    dec a
    jr z, .mario
    ld a, e
    add 144
    ld e, a
    jr nc, .mario
    inc d
.mario:
    ld a, e
    add LOW(GsCols)
    ld e, a
    ld a, d
    adc HIGH(GsCols)
    ld d, a
    ld b, 8

.cell:
    ldh a, [rSTAT]
    and 2
    jr nz, .cell

    ; idle time: interrupts must find VBK = 0
    di
    ld a, 1
    ldh [rVBK], a
    ld a, [de]
    ld [hl+], a
    xor a
    ldh [rVBK], a
    ei
    inc de
    dec b
    jr nz, .cell
    ldh a, [hGsRow]
    inc a
    ldh [hGsRow], a
    jr .row

; A = whole lines until the next VBlank starts; 0 once it has come since the game's wait began (as LinesLeft)
GsLinesLeft:
    ld a, [wVblankCame]
    and a
    ld a, 0
    ret nz
    ldh a, [rLY]
    cp 144
    jr nc, .vblank
    cpl
    add 145
    ret

.vblank:
    cpl
    add 43                      ; 298 - LY
    ret

GsCols:
INCLUDE "gamesel_cols.inc"
    ASSERT @ <= $8000


SECTION "data select words", ROMX[$7F9E], BANK[DX_ROOM_BANK]

; (WalkSetup) A word in a file's box (CONTINUE, COMPLETE!!) runs over the cells of Wario's face, so there they take the
; text's own colors, on both maps (each has one file picked), and his two sprites stay away
FileWords::
    ld de, wRoomLut + 1         ; his sprites' X
    ld hl, $9800 + 32 * 6 + 10
    call .file
    ld hl, $9800 + 32 * 12 + 10
.file:
    call .hblank
    ld a, [hl]
    cp $30                      ; the first of the words' tiles (his face is $23-$25, an empty box $28)
    jr c, .next
    call .cells
    set 2, h                    ; ($9C00's)
    call .cells
    ld a, l
    sub 32
    ld l, a
    call .cells
    res 2, h
    call .cells
    ld a, $FF
    ld [de], a
    set 2, e
    ld [de], a
    res 2, e

.next:
    ld a, e
    add 8
    ld e, a
    ret

.cells:
    call .hblank
    ld a, 1
    ldh [rVBK], a
    ld a, 6
    ld [hl+], a
    ld [hl+], a
    ld [hl-], a
    dec l
    xor a
    ldh [rVBK], a
    ret

.hblank:
    ldh a, [rLCDC]
    add a
    ret nc
.drawing:
    ldh a, [rSTAT]
    and 3
    cp 3
    jr nz, .drawing

.wait:
    ldh a, [rSTAT]
    and 3
    jr nz, .wait
    ret
    ASSERT @ <= $8000
