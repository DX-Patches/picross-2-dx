; Picross 2 DX (EN) - Mario's portrait in its own colors on Easy Picross and How to Play.
; The game animates it by rewriting its tiles ($83-$9F). In idle time before each VBlank (IdleEngine) the engine
; recolors each changed tile per pixel position (design/portrait.py) into VRAM bank 1, outside the game's own work.

INCLUDE "common.inc"

SECTION "portrait code", ROMX[$7C47], BANK[DX_PORTRAIT_BANK]

; Called from IdleEngine with time left before VBlank (or from the game's delay loop)
PortraitIdle::
    ld a, [wDxPortrait]
    and a
    ret z
    ldh a, [hHashPending]
    and a
    call nz, PictureHashes
    ldh a, [hCopyNew]
    and a
    jr z, .hold

    ; the game copied tiles: a known picture's recolored copy goes in whole at the next VBlank;
    ; anything else gets every tile again with the masks that fit it
    xor a
    ldh [hCopyNew], a
    ld a, [wDxPortGeneric]
    push af
    ldh a, [hCopySrc]
    ld l, a
    ldh a, [hCopySrc + 1]
    ld h, a
    call PortraitPicture
    jr nc, .unknown
    call PictureStart
    pop af
    ret

.unknown:
    pop af
    ld a, 29
    ldh [hForce], a
.hold:
    ; while the game copies a known picture into bank 0, its tiles aren't to be recolored; one
    ; with zones of its own keeps them held (the rest, the clock, still change with the game)
    ld hl, hScanHold
    ld a, [hl]
    and a
    jr z, .scan
    ld a, [wDxPortGeneric]
    dec a
    jr z, .frame
    dec a
    jr z, .scan
    ; Quick Picross keeps them held too: only the next picture changes them there, and a byte the game's copy lost to
    ; the line interrupt would be painted
    ldh a, [hWalk]
    bit 5, a
    jr nz, .scan
.frame:
    dec [hl]
.scan:
    call PortLinesLeft
    cp 16                       ; a changed tile's read, recolor and write, with room to spare
    ret c

    ; and the overlays' lookup and list after a change (overlay.asm)
    ld b, a
    ld a, [wOvlDirty]
    and a
    jr z, .room
    ld a, b
    cp 16 + 8
    ret c
.room:
    ldh a, [hScan]
    push af
    call ScanHeld
    jr c, .held
    pop af
    push af
    call PortraitCheck
.held:
    pop af
    inc a
    cp 32
    jr c, .next
    ld a, 3
.next:
    ldh [hScan], a
    jr .scan

; Every portrait tile, when the screen is set up: all forced, then PortraitNext (or StubPortTile)
; for each of the 29 (their copy in the setup buffer)
PortraitStart::
    xor a
    ldh [hCopyNew], a
    ldh [hPicLen], a
    ldh [hScanHold], a
    ldh [hHashPending], a
    ld a, 29
    ldh [hForce], a
    ld a, $1D                   ; (the clock, $9D-$9F, first: the scan comes back to it first)
    ldh [hScan], a
    ret

; (WRAM bank 2 on) the next tile, in the setup buffer
PortraitNext::
    ldh a, [hScan]
    push af
    ld de, wSetupBuf
    call PortraitCheckAt
    pop af
    inc a
    cp 32
    jr c, .next
    ld a, 3
.next:
    ldh [hScan], a
    ret

; A = tile number - $80 (3-31): read it from bank 0; if it changed since it was last recolored
; (or a new picture forces it), its 8 rows, recolored, into the same tile in VRAM bank 1
PortraitCheck:
    ld de, $8800
; DE = where tile $80 is: VRAM, or the screen's setup buffer (WRAM, taken as the LCD off)
PortraitCheckAt:
    ld l, a
    ld h, 0
    add hl, hl
    add hl, hl
    add hl, hl
    add hl, hl
    add hl, de
    push hl
    push af
    ld c, LOW(hTileBuf)
    ld b, 4
    ld a, h
    cp $A0
    jr nc, .read_off
    ldh a, [rLCDC]
    add a
    jr nc, .read_off

.read:
    ; no interrupt between the wait and the reads (a late return would read during drawing)
    call LycGuard
    di
    call WaitVram
REPT 4
    ld a, [hl+]
    ldh [c], a
    inc c
ENDR
    ei
    dec b
    jr nz, .read
    jr .hash_start

.read_off:
    ld a, [hl+]
    ldh [c], a
    inc c
    ld a, c
    cp LOW(hTileBuf) + 16
    jr c, .read_off
.hash_start:
    ; D = sum of the bytes, E = a rotate-and-xor of them
    ld c, LOW(hTileBuf)
    ld de, 0

.hash:
    ldh a, [c]
    ld b, a
    add d
    ld d, a
    ld a, e
    rlca
    xor b
    ld e, a
    inc c
    ld a, c
    cp LOW(hTileBuf) + 16
    jr c, .hash
    pop af
    add a
    add LOW(hHash)
    ld c, a
    ldh a, [hForce]
    and a
    jr z, .compare
    dec a
    ldh [hForce], a
    jr .changed

.compare:
    ldh a, [c]
    cp d
    jr nz, .changed
    inc c
    ldh a, [c]
    dec c
    cp e
    jr nz, .changed
    pop hl
    ret

.changed:
    ld a, d
    ldh [c], a
    inc c
    ld a, e
    ldh [c], a

    ; its overlay sprite gets looked up again (overlay.asm)
    ld b, DX_OVLE_BANK
    ld de, OvlMarkTile
    call FarCall
    pop hl
    ; fall through

; HL = a portrait tile whose bank-0 bytes are in hTileBuf: recolored, into VRAM bank 1.
; Each output plane picks, per pixel, one of four mask bits by the pixel's two input bits.
PortraitTile:
    push hl
    ld a, l
    sub LOW(PORTRAIT_FIRST)
    ld e, a
    ld a, h
    sbc HIGH(PORTRAIT_FIRST)
    and 1                       ; (the setup buffer sits $5000 above, wSetupBuf)
    ld d, a

    ; Wario's Quick Picross: the clock's lines of his bottom row (tiles $9A-$9F) by a table per tile
    ld a, [wDxTheme]
    cp 20
    jr nz, .mario
    ld a, d
    and a
    jr z, .mario
    ld a, e
    sub $70
    jr c, .mario
    srl a
    ld e, a
    ld d, 0
    ld hl, PortraitWarioRow
    jr .one_table

.mario:
    ld a, [wDxPortGeneric]
    cp 1
    jr z, .generic
    sla e                       ; 8 mask bytes per row
    rl d
    sla e
    rl d
    ld hl, PortraitMasks
    xor a
    jr .flag

.generic:
    srl d                       ; 8 per tile
    rr e
    ld a, e
    and $F8
    ld e, a
    ld hl, PortraitGeneric
.one_table:
    ld a, 1
.flag:
    ldh [hTileGeneric], a
    add hl, de
    ld c, LOW(hTileBuf)

.row:
    ldh a, [c]
    ld d, a
    inc c
    ldh a, [c]
    ld e, a
    dec c
    push bc
    ld a, [hl+]
    and d
    xor [hl]
    inc hl
    ld b, a
    ld a, [hl+]
    and d
    xor [hl]
    inc hl
    xor b
    and e
    xor b
    ld c, a
    ld a, [hl+]
    and d
    xor [hl]
    inc hl
    ld b, a
    ld a, [hl+]
    and d
    xor [hl]
    inc hl
    xor b
    and e
    xor b
    ld b, a
    ld a, c
    pop de
    ld c, e
    ldh [c], a
    inc c
    ld a, b
    ldh [c], a
    inc c
    ldh a, [hTileGeneric]
    and a
    jr z, .next_row
    ld a, l                     ; the cell's 8 bytes again
    sub 8
    ld l, a
    jr nc, .next_row
    dec h
.next_row:
    ld a, c
    cp LOW(hTileBuf) + 16
    jr c, .row
    pop hl
    ld c, LOW(hTileBuf)
    ld b, 4
    ld a, [wDxTheme]
    cp 20
    jr nz, .all
    ld b, 1                     ; his picture has the row's colors but for its last lines, the clock's
    ld c, LOW(hTileBuf) + 12
    ld a, l
    add 12
    ld l, a

.all:
    ld a, h
    cp $A0
    jr nc, .write_off
    ldh a, [rLCDC]
    add a
    jr nc, .write_off
.write:
    ; no interrupt between the wait and the writes, and none may find VBK = 1
    call LycGuard
    di
    call WaitVram
    ld a, 1
    ldh [rVBK], a
REPT 4
    ldh a, [c]
    ld [hl+], a
    inc c
ENDR
    xor a
    ldh [rVBK], a
    ei
    dec b
    jr nz, .write
    ret

.write_off:
    ld a, 1
    ldh [rVBK], a
.copy_off:
    ldh a, [c]
    ld [hl+], a
    inc c
    ld a, c
    cp LOW(hTileBuf) + 16
    jr c, .copy_off
    xor a
    ldh [rVBK], a
    ret

; Wario's Quick Picross portrait (the screen being set up)
PortraitWario::
    ld hl, PictureWario
    jp PictureStart

; VBlank, the game copying tiles into the portrait: a known picture's recolored copy goes in
; by DMA right away (PictureVBlank); anything else waits for PortraitIdle
PortraitVBlank::
    ldh a, [hCopySrc]
    ld l, a
    ldh a, [hCopySrc + 1]
    ld h, a
    call PortraitPicture
    ret nc
    xor a
    ldh [hCopyNew], a
    ; fall through

; HL = a known picture: blocks, destination, kind (0 the resting face's masks fit, 2 zones of
; its own), its recolored copy, then the first portrait tile's slot, a count and their hashes
PictureStart:
    ld a, [hl+]
    ldh [hPicLen], a
    ld a, [hl+]
    ldh [hPicDst], a
    ld a, [hl+]
    ldh [hPicDst + 1], a
    ld a, [hl+]
    ld [wDxPortGeneric], a
    ld a, [hl+]
    ldh [hPicSrc], a
    ld a, [hl+]
    ldh [hPicSrc + 1], a
    ld a, l
    ldh [hPicHdr], a
    ld a, h
    ldh [hPicHdr + 1], a

    ; the game's own copy into bank 0 takes a while: the scan leaves it be meanwhile
    ld a, 30
    ldh [hScanHold], a
    ldh [hHashPending], a
    ldh [hOamDirty], a          ; (found in idle time) VBlank goes to the engine
    ret

; A = a portrait slot: carry while the game is still copying the known picture over it
ScanHeld:
    ld b, a
    ldh a, [hScanHold]
    and a
    ret z
    ldh a, [hPicLast]
    cp b
    jr c, .free
    ldh a, [hPicFirst]
    dec a
    cp b
    ret                         ; carry: first <= slot <= last

.free:
    and a
    ret

; The known picture's tile hashes, where the scan keeps them
PictureHashes::
    xor a
    ldh [hHashPending], a
    ldh a, [hPicHdr]
    ld l, a
    ldh a, [hPicHdr + 1]
    ld h, a
    ld a, [hl+]
    ldh [hPicFirst], a
    ld b, a
    add a
    add LOW(hHash)
    ld c, a
    ld a, [hl+]
    add b
    dec a
    ldh [hPicLast], a
    sub b
    inc a
    add a
    ld b, a
    ld a, [wDxPortGeneric]
    cp 2
    jr z, .mark                 ; zones of its own: held until the next picture, no hashes

.hash:
    ld a, [hl+]
    ldh [c], a
    inc c
    dec b
    jr nz, .hash
.mark:
    ; the picture's overlay sprites get looked up again (overlay.asm)
    ld b, DX_OVLE_BANK
    ld de, OvlMark
    jp FarCall

; HL = copy source, wCopyBank its bank. A known picture: carry, HL = its header (PictureStart).
; Anything else gets each cell's plain colors.
PortraitPicture:
    ld a, [wCopyBank]
    ld b, a
    ld de, PortraitSources
.next:
    ld a, [de]
    and a
    jr z, .other
    inc de
    cp b
    jr nz, .skip_lo
    ld a, [de]
    cp l
    jr nz, .skip_lo
    inc de
    ld a, [de]
    cp h
    jr nz, .skip_hi
    inc de
    ld a, [de]
    ld l, a
    inc de
    ld a, [de]
    ld h, a
    scf
    ret

.skip_lo:
    inc de
.skip_hi:
    inc de
    inc de
    inc de
    jr .next

.other:
    ld a, 1
    ld [wDxPortGeneric], a
    and a
    ret

; Interrupts on: wait out the two lines before LYC, so the wait after it (interrupts off, up to a line)
; can't hold back the game's LYC handler (its mid-screen LCDC switch is timed)
LycGuard:
    ldh a, [rLYC]
    ld e, a
.wait:
    ldh a, [rLY]
    sub e
    add 2
    cp 2
    jr c, .wait
    ret

; Until four VRAM accesses are safe (the LCD is on): early in VBlank at once, else at the start
; of the next HBlank (OAM search after it is safe too)
WaitVram:
    ldh a, [rLY]
    cp 144
    jr nc, .vblank
.busy:
    ldh a, [rSTAT]
    and 3
    jr z, .busy

.hblank:
    ldh a, [rSTAT]
    and 3
    ret z
    dec a
    jr nz, .hblank
    jr WaitVram                 ; VBlank began

.vblank:
    cp 152
    ret c
    jr WaitVram                 ; its last lines: on to line 0

; A = whole lines until the next VBlank starts; 0 once a VBlank has come since the game's
; wait began (its flag), so idle work never holds the game past its frame. In the game's delay
; loop: plenty, until 140 DIV steps (about half the round) have gone.
PortLinesLeft:
    ldh a, [hDelayMode]
    and a
    jr z, .frame

    ; in the game's delay loop: only until the next interrupt (VBlank, or the game's LYC line),
    ; as DelayWork repays all the time its slice takes and the original's loop has the
    ; handlers' time on top
    ldh a, [rDIV]
    ld hl, hDelayDiv
    sub [hl]
    cp 140
    ld a, 0
    ret nc
    ldh a, [rLY]
    ld l, a
    cp 144
    jr nc, .dvbl
    cpl
    add 145                     ; 144 - LY
    jr .lyc

.dvbl:
    cpl
    add 43                      ; 298 - LY
.lyc:
    ld h, a
    ldh a, [rIE]
    bit 1, a
    jr z, .lines
    ldh a, [rSTAT]
    bit 6, a
    jr z, .lines
    ldh a, [rLYC]
    sub l
    jr z, .lines                ; (this line's has been)
    jr nc, .ahead
    add 154
.ahead:
    cp h
    jr nc, .lines
    ld h, a
.lines:
    ld a, h
    ret

.frame:
    ld a, [wVblankCame]
    and a
    jr z, .time
    xor a
    ret

.time:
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
