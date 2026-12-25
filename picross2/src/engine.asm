; Picross 2 DX (EN) - the DX CGB color engine (Bank $14, $6200..$7FFF).
; Supports RLE static BG attribute maps and tile-ID LUT maps (for the scrolling Study/Stage rooms),
; plus an unrolled 128-byte CGB palette upload (~2.8 scanlines) from DX_PAL_BANK ($05).

INCLUDE "common.inc"
INCLUDE "banks.inc"

SECTION "dx engine", ROMX[$6200], BANK[DX_ENGINE_BANK]

; ============================================================================
; A new screen. The original's FadeIn takes no time and every fade-in starts with four delay rounds of white (BGP 0,
; DX's step 3), so the hook only notes the screen and the first round (DelayWork) runs the setup with the LCD on.
; ============================================================================

; In: C = SGB ATF screen ID ($00..$22), DE = SGB palette base ($0008..$01E8)
ApplyScreen::
    ldh a, [rDIV]
    ldh [hSetupLast], a
    xor a
    ldh [hSetupNet], a
    ldh [hSetupNet + 1], a

    ; the way in and out around this (its DIV steps leave it out), less FadeIn's own check
    ldh a, [hDebt]
    add APPLY_ROUNDS
    ldh [hDebt], a
    ldh a, [hDebt + 1]
    adc 0
    ldh [hDebt + 1], a
    call OverlaysOff
    xor a
    ldh [hDelayMode], a
    ldh [hOamDirty], a          ; (no DX work in the setup's VBlanks: sprites and palettes after it)
    ld [wOamKeep], a
    inc a
    ld [wDxSetup], a
    ld a, c
    ld [wDxScreenRaw], a
    ld h, d
    ld l, e
    ld b, BANK(ThemeOf)
    ld de, ThemeOf
    call FarCall
    ld a, [wDxTheme]

    ; the stage rooms (themes 11-16) are shared by Mario and Wario: walking colors by character
    sub 11
    cp 6
    ld a, 0
    jr nc, .char
    ld a, [wCharacter]
    inc a
.char:
    ldh [hCharObj], a
    ld a, $A5
    ld [wDxInitDone], a

    ; nothing of the last screen's runs meanwhile
    call ThemeRecord
    ld a, [hl+]
    ld [wDxPalLo], a
    ld a, [hl+]
    ld [wDxPalHi], a
    ld a, [hl+]
    ld [wDxSprHi], a
    ld a, [hl+]
    ld [wDxLutHi], a
    call SplitOff
    xor a
    ld [wDxPortrait], a
    ldh [hWalk], a
    ldh [hOvlAdd], a
    ldh [hPicLen], a
    ldh [hGsSide], a
    ldh [hWinCopy], a
    call TitleOff
    jp Tick

; Leaving the portrait's screens: the game's clears spared its overlay sprites (wOamKeep), so they'd stand over the next
; screen until its own first clear
OverlaysOff:
    ldh a, [hWalk]
    bit 2, a
    ret z
    ld hl, $C09F
.sprite:
    ld a, [hl-]
    dec l
    dec l
    and $08                     ; (the bank bit: only they have it there)
    jr z, .next
    ld [hl], 0
.next:
    dec l
    ld a, l
    inc a
    jr nz, .sprite
    ret

; HL = the theme's record (9 bytes):
;   +0: dw pal_ptr          (5 fade steps * 128B in DX_PAL_BANK)
;   +2: db spr_hi           (high byte of page-aligned 256B OAM table in Bank $14)
;   +3: db lut_hi           (0 = RLE attr map; non-zero = high byte of 256B tile-ID LUT)
;   +4: db win_attr         (the $9C00 map's attributes; $FF = a copy of $9800's)
;   +5: dw bank1_tiles_ptr  (0 = none)
;   +7: dw attr_rle_ptr     (0 if lut_hi != 0, else RLE 32x18 BG attr map into $9800)
ThemeRecord:
    ld a, [wDxTheme]
    ld l, a
    ld h, 0
    add hl, hl
    ld de, ThemeTable
    add hl, de
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ret

; FadeIn's first delay round: the screen's setup, with VRAM written only where the PPU allows. Each piece first makes
; room before the next interrupt (Room). The setup's time and the hook's (hSetupNet, counted from DelayWork's start),
; less the interrupts', comes off the delay rounds (hDebt), as the original's loop has the interrupts on top.
SetupWork:
    di
    xor a
    ld [wDxSetup], a
    call StubLoad
    call ThemeRecord
    ld de, 4
    add hl, de

    ; the $9C00 map's attributes; $FF = this screen's own, copied there with them below
    ld a, [hl+]
    ld c, a
    inc a
    jr nz, .win
    ld c, a
    inc a
    ldh [hWinCopy], a
.win:
    push hl
    ldh a, [hWinFill]
    cp c
    call nz, FillWindow
    pop hl

    ; Bank-1 tiles
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld d, a
    push hl
    ld a, d
    or e
    call nz, TileRecords
    pop hl

    ; BG attribute map ($9800): either Tile-ID LUT (32x32) or RLE map
    ld a, [hl+]
    ld e, a
    ld d, [hl]

    ; 30x30 puzzles: the screen turns with the quarter (screens $08-$0B), each with its own map
    ld a, [wDxTheme]
    sub 8
    cp 2
    jr nc, .attr_ptr
    ld a, [wDxScreenRaw]
    sub 8
    add a
    add LOW(AttrGameplay)
    ld l, a
    ld a, 0
    adc HIGH(AttrGameplay)
    ld h, a
    ld a, [hl+]
    ld d, [hl]
    ld e, a
.attr_ptr:
    ld a, [wDxLutHi]
    and a
    jr nz, .lut
    ld a, d
    or e
    call nz, AttrRle
    jr .attr_done

.lut:
    ; a stage room with cells of its own reads its LUT from WRAM (RoomLut)
    ld b, 24
    call Room
    ld b, DX_ROOMLUT_BANK
    ld de, RoomLut
    call FarCall
    call AttrLut
.attr_done:
    call TitleSetup
    call PortraitSetup
    call WalkSetup

    ; the sprites again with the final tables (VBlanks in the setup used the record's); only the
    ; title keeps hOamDirty set
    call ColorOAM
    ld a, [wDxSwap]
    ldh [hOamDirty], a
    ld a, 1
    ld [wDxForcePal], a
    call Tick
    call SetupDebt
    ei
    ret

; hSetupNet += the DIV steps since hSetupLast (TickAt: A = DIV, read when the time ends)
Tick:
    ldh a, [rDIV]
TickAt:
    push bc
    ld c, a
    ldh a, [hSetupLast]
    ld b, a
    ld a, c
    ldh [hSetupLast], a
    sub b
    ld b, a
    ldh a, [hSetupNet]
    add b
    ldh [hSetupNet], a
    jr nc, .done
    ldh a, [hSetupNet + 1]
    inc a
    ldh [hSetupNet + 1], a
.done:
    pop bc
    ret

; hDebt += hSetupNet's DIV steps in delay iterations (64 M-cycles a step, 10 an iteration)
SetupDebt:
    ldh a, [hSetupNet]
    ld l, a
    ldh a, [hSetupNet + 1]
    and 7                       ; (x32 has to fit; 2048 steps would be 7 frames)
    ld h, a
REPT 5
    add hl, hl
ENDR
    xor a
    ld b, 16

.div5:
    add hl, hl
    rla
    cp 5
    jr c, .bit
    sub 5
    inc l
.bit:
    dec b
    jr nz, .div5
    ldh a, [hDebt]
    add l
    ldh [hDebt], a
    ldh a, [hDebt + 1]
    adc h
    ldh [hDebt + 1], a
    ret

; This round's count (hDelayCount) less what hDebt still owes, down to 1
PayDebt:
    ldh a, [hDebt]
    ld e, a
    ldh a, [hDebt + 1]
    ld d, a
    ldh a, [hDelayCount]
    sub 1
    ld c, a
    ldh a, [hDelayCount + 1]
    sbc 0
    ld b, a                     ; BC = what the round can give
    ld a, c
    sub e
    ld l, a
    ld a, b
    sbc d
    jr c, .short
    ld h, a
    inc hl
    ld a, l
    ldh [hDelayCount], a
    ld a, h
    ldh [hDelayCount + 1], a
    xor a
    ldh [hDebt], a
    ldh [hDebt + 1], a
    ret

.short:
    ld a, e
    sub c
    ldh [hDebt], a
    ld a, d
    sbc b
    ldh [hDebt + 1], a
    ld a, 1
    ldh [hDelayCount], a
    xor a
    ldh [hDelayCount + 1], a
    ret

; B = lines the work ahead needs. An interrupt due sooner (VBlank, or the game's LYC line) is
; taken now and its time left out of the setup's. Out: A = whole lines before the next one
; ($FF with the LCD off). Interrupts stay off; BC, DE, HL kept.
Room:
    push bc
    push de
    call Tick
.again:
    ldh a, [rLCDC]
    add a
    ld a, $FF
    jr nc, .done
    ldh a, [rIE]
    ld c, a
    ldh a, [rIF]
    and c
    and 3
    jr nz, .take
    ldh a, [rLY]
    cp 144
    jr nc, .again               ; (the rest of VBlank)
    call IrqLines
    dec a
    cp b
    jr c, .wait                 ; too close: until it comes

.done:
    pop de
    pop bc
    ret

.wait:
    ; (interrupts off: the halt ends when one is requested, and it is taken at once, as in the
    ; original's loop; the nop is for the halt bug, if one was requested just before)
    halt
    nop
.take:
    ldh a, [rDIV]               ; the setup's time ends as the interrupt comes (A comes back)
    ei
    nop
RoomBack::
    di
    ld e, a
    ldh a, [rDIV]               ; the interrupt's end: only its own time is left out
    ld d, a
    ld a, e
    call TickAt
    ld a, d
    ldh [hSetupLast], a
    jr Room.again

; A = lines until the next interrupt's line begins: VBlank (line 144), or the game's LYC line
IrqLines:
    ldh a, [rLY]
    ld e, a
    ld d, $FF
    ldh a, [rIE]
    ld c, a
    bit 0, c
    jr z, .lyc
    ld a, e
    cp 144
    jr nc, .in_vbl
    cpl
    add 145                     ; 144 - LY
    jr .vbl

.in_vbl:
    cpl
    add 43                      ; 298 - LY
.vbl:
    ld d, a
.lyc:
    bit 1, c
    jr z, .done
    ldh a, [rSTAT]
    bit 6, a
    jr z, .done
    ldh a, [rLYC]
    cp 154
    jr nc, .done
    sub e
    jr z, .wrap                 ; this line's has been (it would be pending)
    jr nc, .ahead
.wrap:
    add 154
.ahead:
    cp d
    ret c
.done:
    ld a, d
    ret

; B = lines a unit of work needs: Room, then C = the last line one may start on
Deadline:
    call Room
    sub b
    ld b, a
    ldh a, [rLY]
    add b
    ld c, a
    ret

; Interrupts off: until a new HBlank begins (at once with the LCD off). About 40 M-cycles of VRAM
; follow it, the HBlank and the next line's OAM search.
Edge:
    ldh a, [rLCDC]
    add a
    ret nc
.m3:
    ldh a, [rSTAT]
    and 3
    cp 3
    jr nz, .m3

.m0:
    ldh a, [rSTAT]
    and 3
    jr nz, .m0
    ret

; A = VRAM bank, B = ROM bank of the source, C = 16-byte blocks, HL = source, DE = destination
; (both 16-aligned): GDMA in HBlank bursts between the interrupts. HL and DE move on.
GdmaAll:
    push hl
    ld hl, rSVBK
    ld [hl], 2
    ld [StubVbk + 1], a
    ld a, b
    ld [StubBank + 1], a
    ld [hl], 1
    pop hl

.part:
    ld b, 3
    call Room
    sub 2
    ld b, a                     ; bursts before the next interrupt
    ldh a, [rLCDC]
    add a
    jr nc, .go
    srl b                       ; with the screen on, each burst takes two lines
    jr nz, .go
    inc b
.go:
    ld a, 2
    ldh [rSVBK], a
    call StubGdma
    ld a, 1
    ldh [rSVBK], a
    ld a, c
    and a
    jr nz, .part
    ret

; The setup's helpers run from WRAM bank 2, as they switch ROM banks: copied there once
StubLoad:
    ld a, 2
    ldh [rSVBK], a
    ld a, [StubMark]
    cp $5A
    jr z, .done
    ld hl, StubImage
    ld de, StubStart
    ld bc, StubImageEnd - StubImage
    ld a, BANK(StubImage)
    call FarCopy
.done:
    ld a, 1
    ldh [rSVBK], a
    ret

; C = the value for every attribute of the $9C00 map (VRAM bank 1)
FillWindow:
    ld a, c
    ldh [hWinFill], a
    ld b, 26
    call Room
    ld a, 2
    ldh [rSVBK], a
    call StubFill
    ld a, 1
    ldh [rSVBK], a
    ld hl, wSetupBuf
    ld de, $9C00
    ld bc, (DX_ENGINE_BANK << 8) | 64
    ld a, 1
    jp GdmaAll

; DE = Bank-1 tiles: a count of {dw destination, 16 bytes}, or $FF and one block {db bank,
; dw source, dw destination, dw length} (16-aligned, by GDMA)
TileRecords:
    ld h, d
    ld l, e
    ld a, [hl+]
    and a
    ret z
    inc a
    jr z, .far
    dec a
    ld c, a

.tile:
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld d, a
    ld b, 6
    call Room
    ld a, 1
    ldh [rVBK], a
    ld b, 4

.burst:
    call Edge
REPT 4
    ld a, [hl+]
    ld [de], a
    inc de
ENDR
    dec b
    jr nz, .burst
    xor a
    ldh [rVBK], a
    dec c
    jr nz, .tile
    ret

.far:
    ld a, [hl+]
    ld b, a
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld d, a
    push de
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld d, a
    ld a, [hl+]
    ld c, a
    ld a, [hl]
REPT 4
    srl a
    rr c
ENDR
    pop hl
    ld a, 1
    jp GdmaAll

; DE = an RLE attribute map (32x18): into the buffer, then by GDMA to $9800 (and $9C00, hWinCopy)
AttrRle:
    ld h, d
    ld l, e
    ld de, wSetupBuf
    ld b, 13
    call Deadline
.next:
    ldh a, [rLY]
    cp c
    jr c, .record
    ld b, 13
    call Deadline
.record:
    ld a, 2
    ldh [rSVBK], a
    call StubRle
    ld a, 1
    ldh [rSVBK], a
    jr nz, .next
    ld hl, wSetupBuf
    ld de, $9800
    ld bc, (DX_ENGINE_BANK << 8) | (32 * 18 / 16)
    ld a, 1
    call GdmaAll
    ldh a, [hWinCopy]
    and a
    ret z
    ld a, $FE
    ldh [hWinFill], a
    ld hl, wSetupBuf
    ld de, $9C00
    ld bc, (DX_ENGINE_BANK << 8) | (32 * 18 / 16)
    ld a, 1
    jp GdmaAll

; HL = VRAM bank 0, DE = the buffer, B = 4-byte groups (0 = 256): read, one group an HBlank
ReadVram:
    ld c, 0
    ld a, b
.group:
    push af
    ldh a, [rLY]
    cp c
    jr c, .go
    ld b, 3
    call Deadline
.go:
    ld a, 2
    ldh [rSVBK], a
    call StubRead
    ld a, 1
    ldh [rSVBK], a
    ld a, e
    and a
    jr nz, .same
    inc d
.same:
    pop af
    dec a
    jr nz, .group
    ret

; Every cell of $9800 (the taller rooms scroll down past row 17): its tile ID read in HBlanks
; into the buffer, through the LUT there, and out to VRAM bank 1 by GDMA
AttrLut:
    xor a
    ld [wDxScrollRow], a
    ld hl, $9800
    ld de, wSetupBuf
    ld b, 0
    call ReadVram

    ; the LUT, in place
    ld a, [wDxLutHi]
    ld b, a
    ld hl, wSetupBuf
.chunk:
    push bc
    ld b, 7
    call Room
    pop bc
    ld a, 2
    ldh [rSVBK], a
    call StubLook
    ld a, 1
    ldh [rSVBK], a
    ld a, h
    cp HIGH(wSetupBuf) + 4
    jr nz, .chunk
    ld hl, wSetupBuf
    ld de, $9800
    ld bc, (DX_ENGINE_BANK << 8) | 64
    ld a, 1
    jp GdmaAll

; ============================================================================
; The palettes, in VBlank, when BGP shows another fade step. Out: carry set if they were uploaded
; ============================================================================
SyncPalettesVBlank::
    ld a, [wDxInitDone]
    cp $A5
    jr nz, .no_change
    ld a, [wDisableVbl]
    and a
    jr nz, .no_change

    ld a, [wDxForcePal]
    and a
    jr nz, .reload
    ld a, [wShadowBgp]
    ld b, a
    ld a, [wDxLastBgp]
    cp b
    jr z, .no_change

    ; a BGP that maps to the fade step on screen (the game's flashes) needs no upload
    ld a, b
    ld [wDxLastBgp], a
    call BgpToStep
    ld b, a
    ld a, [wDxStep]
    cp b
    jr nz, .reload
.no_change:
    call RestoreTopPal
    and a
    ret

.reload:
    xor a
    ld [wDxForcePal], a
    ld a, [wSplitScreen]
    and a
    jr nz, .scroll
    ld a, [wShadowLcdc]
    bit 7, a
    jr z, .scroll
    ldh [rLCDC], a
.scroll:
    call EarlyScroll
    call UploadPalettesFast
    scf
    ret

; The game's scroll and window for this frame, before work that can run past line 0 (its own writes come
; after that: they left the top lines a pixel behind while a room scrolls, and a header drawn in the
; window a line low as a fade steps)
EarlyScroll:
    ld hl, wGameScx
    ld a, [hl+]
    ldh [rSCX], a
    ld a, [hl+]
    ldh [rSCY], a
    ld a, [hl+]
    ldh [rWX], a
    ld a, [hl]
    ldh [rWY], a
    ret

UploadPalettesFast:
    ld a, [wShadowBgp]
    ld [wDxLastBgp], a
    call BgpToStep
    ld [wDxStep], a
    rrca
    ld c, a
    and $80
    ld e, a
    ld a, c
    and $07
    ld d, a
    ld a, [wDxPalLo]
    add a, e
    ld l, a
    ld a, [wDxPalHi]
    adc a, d
    ld h, a
    ld b, DX_PAL_BANK
    ld de, WritePal128Fast      ; (HL = source)
    call FarCall
    ldh a, [hCharObj]
    and a
    ret z
    ld b, DX_ROOM_BANK
    ld de, WriteDataSel
    cp DATASEL_OBJ
    jp z, FarCall

    ; the room's scene colors first, so they land before the frame starts
    ld b, DX_ROOM_BANK
    ld de, WriteRoomPals
    call FarCall
    ld b, DX_SIGN_BANK
    ld de, WriteSignPals
    call FarCall
    ld b, DX_CHAMBER_BANK
    ld de, WriteChamberPals
    call FarCall
    ld b, DX_PAL_BANK
    ld de, WriteCharObj
    jp FarCall

; A = the game's BGP: A = the fade step it shows (0 the full colors, 3 white, 4 black)
BgpToStep:
    and a
    jr z, .white
    inc a
    jr z, .black
    dec a
    cp $80
    jr c, .two
    cp $C0
    ld a, 1
    ret c
    dec a
    ret

.two:
    ld a, 2
    ret
.white:
    ld a, 3
    ret
.black:
    ld a, 4
    ret

; The portrait's next picture, recolored, into VRAM bank 1 in one general DMA (8 cycles a
; block), so the face never shows half old and half new; early in VBlank only
PictureVBlank:
    ldh a, [rLY]
    sub 144
    cp 150 - 144
    ret nc                      ; (the next frame's line 0 is too late as well)
    ldh a, [hPicSrc + 1]
    ldh [rHDMA1], a
    ldh a, [hPicSrc]
    ldh [rHDMA2], a
    ldh a, [hPicDst + 1]
    ldh [rHDMA3], a
    ldh a, [hPicDst]
    ldh [rHDMA4], a
    ldh a, [hPicLen]
    dec a
    ld c, a
    xor a
    ldh [hPicLen], a
    inc a
    ldh [rVBK], a
    ld a, DX_PICDATA_BANK
    call PictureDma
    xor a
    ldh [rVBK], a
    ret

; Scrolling rooms: 16 tiles' attributes from the tile-ID LUT, a rolling half-row per call, so what scrolls in gets
; its colors
LutRefresh:
    ld a, [wDxLutHi]
    and a
    ret z
    ld d, a
    ld a, [wDxScrollRow]        ; 0..37: the 19 rows on screen, two halves each
    ld c, a
    inc a
    cp 38
    jr c, .row_ok
    xor a
.row_ok:
    ld [wDxScrollRow], a

    ; HL = $9800 + ((SCY / 8 + C / 2) & 31) * 32 + (C & 1) * 16
    ldh a, [rSCY]
    rrca
    rrca
    rrca
    and $1F
    ld b, a
    ld a, c
    srl a
    add b
    and $1F
    ld l, a
    ld h, 0
    add hl, hl
    add hl, hl
    add hl, hl
    add hl, hl
    add hl, hl
    bit 0, c
    jr z, .left
    set 4, l
.left:
    ld a, h
    add a, $98
    ld h, a
    ld b, 16

.row_loop:
    ldh a, [rSTAT]
    and $02
    jr nz, .row_loop

    ; idle time: interrupts must find VBK = 0 (VBlank doesn't save it)
    di
    ld e, [hl]
    ld a, 1
    ldh [rVBK], a
    ld a, [de]
    ld [hl+], a
    xor a
    ldh [rVBK], a
    ei
    dec b
    jr nz, .row_loop
    ret

; The shadow OAM's palettes, by the screen's table (wDxSprHi), then the sprites that DX adds
ColorOAM::
    ld a, [wDxInitDone]
    cp $A5
    ret nz
    ld a, [wOamNext]
    ldh [hOamSeen], a
    ld a, [wDxSwap]
    and a
    jp nz, TitleColorOAM
    ldh a, [hWalk]
    and 3
    jr z, .one_layer
    ld b, DX_LAYER_BANK
    ld de, ColorOAMLayers
    jp FarCall

.one_layer:
    ld hl, $C000
    ld b, 40
    ld a, [wDxSprHi]
    ld d, a
    cp HIGH(SprPuzzle)
    jr nz, .others

    ; the puzzles' pause menu shows in the first sprite: its arrow ($78, a clue strip's tile elsewhere) alone on the
    ; brown box, or a red box's edge, whose numbers and arrow all take the box's own palette
    ld a, [$C002]
    cp $78
    jr z, .arrow
    cp $5C
    jr z, .box
    cp $6D
    jr nz, .loop
.box:
    ld d, HIGH(SprTitle)        ; (all zeros there)
    jr .loop

.others:
    ldh a, [hWalk]
    bit 5, a
    jr z, .loop
    ld b, DX_QUICK_BANK
    ld de, QuickOam
    jp FarCall

.arrow:
    ld a, $10 | ARROW_PAL
    ld [$C003], a
    ld l, 4
    dec b
.loop:
    ld a, [hl+]
    dec a
    cp $EF
    jr nc, .skip                ; hidden (Y 0 or $F0)
    inc l
    ld e, [hl]
    inc l
    ld a, [hl]
    bit 3, a
    jr nz, .own                 ; the portrait's overlays (the game never sets it)
    and $F0
    ld c, a
    ld a, [de]
    bit 4, c
    jr z, .use_obp0
    or $04
.use_obp0:
    or c
    ld [hl], a

.next:
    inc l
    dec b
    jr nz, .loop
    ret

.own:
    ; on the portrait's screens the game's sprites end where the overlays begin
    ldh a, [hWalk]
    bit 2, a
    jr z, .next
    dec l
    dec l
    dec l
    jr .overlays

.skip:
    inc l
    inc l
    inc l

    ; the game packs its sprites from slot 0, so two hidden in a row end them (VBlank is short)
    ld a, [hl]
    dec a
    cp $EF
    jr nc, .end
    dec b
    jr nz, .loop
    ret

.end:
    ld a, l
    sub 4
    ld l, a
.overlays:
    ; HL: the first free slot; the portrait's overlays go there
    ldh a, [hWalk]
    bit 2, a
    ret z
    ld b, DX_OVLE_BANK
    ld de, OvlEmitAt
    jp FarCall

; ============================================================================
; Title: its Bank-1 tiles, map and attributes, the palette swaps and the overlay sprites
; ============================================================================

; Leaving (or redrawing) the title: its overlay sprites hidden and its palette swaps off
TitleOff:
    ld a, [wDxSwap]
    and a
    ret z
    ld hl, TITLE_OAM
    ld b, OVERLAY_BYTES
    ld a, $F0

.hide:
    ld [hl+], a
    dec b
    jr nz, .hide
    xor a
    ld [wDxSwap], a
    ld [wOamKeep], a
    ret

TitleSetup:
    ld a, [wDxTheme]
    and a
    jr z, .title
    cp 22
    ret nz
.title:
    ASSERT (TitleTilesEnd - TitleTiles) % 32 == 0 && (TitleTilesEnd - TitleTiles) <= 32 * 255
    ld hl, TitleTiles
    ld de, $8000
    ld bc, (DX_TITLE_BANK << 8) | ((TitleTilesEnd - TitleTiles) / 32)
    ld a, 1
    call GdmaAll
    ld bc, (DX_TITLE_BANK << 8) | ((TitleTilesEnd - TitleTiles) / 32)
    ld a, 1
    call GdmaAll
    ld a, [wDxTheme]
    and a
    ld hl, TitleAttrLocked
    jr z, .attr
    ld hl, TitleAttrUnlocked
.attr:
    ld a, 1
    call TitleRows
    ld a, [wDxTheme]
    and a
    ld hl, TitleMapLocked
    jr z, .map
    ld hl, TitleMapUnlocked
.map:
    xor a
    call TitleRows

    ; every fade step's swap list into WRAM bank 2 now, so a fade only changes wDxStep
    ld a, [wDxTheme]
    and a
    ld hl, TitleSwapLists
    jr z, .lists
    ld hl, TitleSwapLists + 5 * TITLE_SWAP_LIST
.lists:
    ld de, wDxSwapList

.step:
    ld b, 14
    call Room
    ld a, 2
    ldh [rSVBK], a
    push de
    ld bc, TITLE_SWAP_LIST
    ld a, BANK(TitleSwapLists)
    call FarCopy                ; HL moves on to the next step's list
    pop de
    ld a, 1
    ldh [rSVBK], a
    inc d
    ld a, d
    cp HIGH(wDxSwapList) + 5
    jr nz, .step

    ; the overlay sprites stay in their slots while the title shows (see OamClearTail)
    ld a, [wDxTheme]
    and a
    ld hl, OverlaysLocked
    jr z, .overlays
    ld hl, OverlaysUnlocked
.overlays:
    ld b, 4
    call Room
    ld de, TITLE_OAM
    ld bc, OVERLAY_BYTES
    ld a, DX_TITLE_BANK
    call FarCopy
    ld a, 1
    ld [wDxSwap], a
    ld a, LOW(TITLE_OAM) ^ $A0
    ld [wOamKeep], a
    ret

; VBlank's work in this bank. If it interrupted the game's delay loop, which counts CPU time,
; the time this took (DIV steps) waits in hVblDiv for the VBlank's end (TailRepay), which cuts
; the loop's count by what it cost the round
VBlankEngine::
    ldh a, [rDIV]
    ldh [hVblDiv], a

    ; split screens (title): $8000 tiles back on before line 0, ahead of the work below (the
    ; game does it too, after this)
    ld a, [wSplitScreen]
    and a
    jr z, .no_split
    ld a, [wShadowLcdc]
    set 4, a
    ldh [rLCDC], a
.no_split:
    call VBlankWork

    ; a picture waiting for its overlays brings the next VBlank here too, by a BGP that seems
    ; changed (the palettes' check then finds the same fade step)
    ldh a, [hPicLen]
    and a
    jr z, .no_wait
    ld a, [wShadowBgp]
    cpl
    ld [wDxLastBgp], a
.no_wait:
    ld hl, sp + 16              ; where the interrupt came from: the delay loop, or the setup (Room)
    ld a, [hl+]
    sub $0D
    cp $08
    jr nc, .setup
    ld a, [hl]
    cp $07
    jr nz, .setup

.time:
    ; with the game's music and STAT on, its STAT (pending by the reti) waits for line 0's HBlank
    ; before the driver starts: the engine's time costs the round only past that point (C, a cap
    ; in DIV steps by the line this is on; $FF none)
    ld c, $FF
    ld a, [wDisableVbl]
    and a
    jr nz, .measure
    ldh a, [rIE]
    bit 1, a
    jr z, .measure
    ld a, [wSplitScreen]        ; a split screen (title) reaches its driver later: its cap starts
    and a                       ; SPLIT_CAP_LINES further on
    jr z, .plain
    ld a, SPLIT_CAP_LINES
.plain:
    ld d, a
    ldh a, [rLY]
    sub 144
    jr nc, .capped
    add 154                     ; lines 0 on: 10 + LY
.capped:
    add d
    cp MUSIC_CAP_LINES
    jr nc, .measure
    add LOW(MusicCap)
    ld e, a
    adc HIGH(MusicCap)
    sub e
    ld d, a
    ld a, [de]
    ld c, a

.measure:
    ldh a, [hVblDiv]
    ld b, a
    ldh a, [rDIV]
    sub b
    add 1                       ; the VBlank hook's own share
    cp c
    jr c, .keep
    ld a, c
.keep:
    ldh [hVblDiv], a
    jr .dma

.setup:
    ld a, [hl-]
    cp HIGH(RoomBack)
    jr nz, .none
    ld a, [hl]
    cp LOW(RoomBack)
    jr z, .time
.none:
    xor a
    ldh [hVblDiv], a
.dma:
    ; Easy's sprites, when colored in here, can go in on a visible line. The line or two after the DMA's
    ; start show none of them, and the portrait's have pixels on line 3: from line 1 on it starts at a
    ; line's drawing, and never on line 2
    ldh a, [rLY]
    and a
    ret z
    ldh a, [hWalk]
    cp 4
    ret nz
    ldh a, [hOamHeld]
    and a
    ret nz

.line:
    ldh a, [rLY]
    cp 2
    jr z, .line
    cp 144
    ret nc
.drawing:
    ldh a, [rSTAT]
    and 3
    cp 3
    jr z, .drawing

.search:
    ldh a, [rSTAT]
    and 3
    cp 3
    jr nz, .search
    ret

; HL = what the engine's VBlank work cost: its time (C, DIV steps) in rounds, or the lines past line 0 the tail's wait
; ended at (B is LY just after it), if fewer (then the game's VBlank went past line 0 by itself)
MACRO TAIL_COST
    ; the engine's time in rounds (6.375 a DIV step)
    ld a, c
    ld l, a
    ld h, 0
    add hl, hl
    ld d, h
    ld e, l
    add hl, hl
    add hl, de
    srl a
    srl a
    ld e, a
    srl a
    add e
    ld e, a
    ld d, 0
    add hl, de

    ; the lines past line 0, in rounds, if fewer
    ld a, b
    dec a
    cp TAIL_LINES
    jr nc, .cost\@
    add LOW(TailLineRounds)
    ld e, a
    adc HIGH(TailLineRounds)
    sub e
    ld d, a
    ld a, [de]
    ld e, a
    ld d, 0
    ld a, l
    sub e
    ld a, h
    sbc d
    jr c, .cost\@
    ld h, d
    ld l, e
.cost\@:
ENDM

; Either tail of the game's VBlank ends here (after its HBlank wait and the pops) when the engine left a repay in
; hVblDiv: the delay loop's count (DE, at sp + 8) comes down by what the engine's work cost the round, less what the
; tail's wait for line 0's HBlank took in. The stub turned interrupts off, so LY is read one line on
TailRepay::
    ldh a, [rLY]
    ld b, a
    ldh a, [hVblDiv]
    ld c, a
    xor a
    ldh [hVblDiv], a
    ld hl, sp + 14              ; where the VBlank came from
    ld a, [hl+]
    sub $0D
    cp $08
    jr nc, .setup
    ld a, [hl]
    cp $07
    jr nz, .setup
    TAIL_COST
    ld de, TAIL_ROUNDS
    add hl, de
    ld b, h
    ld c, l
    ld hl, sp + 8
    ld a, [hl+]
    sub c
    ld e, a
    ld a, [hl]
    sbc b
    ld d, a
    jr c, .floor
    or e
    jr nz, .store
.floor:
    ; the round keeps 1 and hDebt takes 1 - (count - repay)
    ld a, 1
    sub e
    ld e, a
    ld a, 0
    sbc d
    ld d, a
    ldh a, [hDebt]
    add e
    ldh [hDebt], a
    ldh a, [hDebt + 1]
    adc d
    ldh [hDebt + 1], a
    ld de, 1

.store:
    ld [hl], d
    dec hl
    ld [hl], e
    ret

.setup:
    ; or the screen's setup: Room took the VBlank and leaves its time out, so hDebt takes this
    ld a, [hl-]
    cp HIGH(RoomBack)
    ret nz
    ld a, [hl]
    cp LOW(RoomBack)
    ret nz
    TAIL_COST
    ld de, TAIL_ROUNDS
    add hl, de
    ldh a, [hDebt]
    add l
    ldh [hDebt], a
    ldh a, [hDebt + 1]
    adc h
    ldh [hDebt + 1], a
    ret

; Rounds (10 cycles) in n lines (114 cycles), and one for a wait that ended mid-HBlank (it got
; there late; HBlank is about half a line)
TailLineRounds:
FOR N, TAIL_LINES
    IF N == 0
        db 0
    ELSE
        db (N * 114 + 5) / 10 + 1
    ENDC
ENDR

; The engine's time that can cost a music VBlank's round, in DIV steps, by the line its work ended on (line 144 first):
; how far past the original's start (line 0's HBlank, after its STAT) the driver begins; the work from here to
; there takes MUSIC_CAP_K cycles, less that, counted from mid-line
MusicCap:
FOR N, MUSIC_CAP_LINES
    IF (N - 10) * 114 + MUSIC_CAP_K <= 0
        db 0
    ELSE
        db ((N - 10) * 114 + MUSIC_CAP_K + 32) / 64
    ENDC
ENDR

; DE (at HL) -= A units of 64 cycles in 10-cycle rounds, never below 1; DE = the result
RepayDelay:
    push hl
    ld l, a
    ld h, 0
    srl a
    srl a
    ld e, a
    srl a
    add e
    ld e, a
    ld d, h
    add hl, hl
    ld b, h
    ld c, l
    add hl, hl
    add hl, bc
    add hl, de                  ; 6.375 rounds per DIV step (6.4 exactly)
    ld b, h
    ld c, l
    pop hl
    ld a, [hl+]
    sub c
    ld e, a
    ld a, [hl]
    sbc b
    ld d, a
    jr c, .floor
    or e
    jr nz, .store
.floor:
    ; the round keeps 1 and hDebt takes 1 - (count - repay)
    ld a, 1
    sub e
    ld e, a
    ld a, 0
    sbc d
    ld d, a
    ldh a, [hDebt]
    add e
    ldh [hDebt], a
    ldh a, [hDebt + 1]
    adc d
    ldh [hDebt + 1], a
    ld de, 1

.store:
    ld [hl], d
    dec hl
    ld [hl], e
    ret

; The game's delay loop starts a round: DX's idle work (the portrait) in a slice of it, then the
; round's count (DE) less the time that took
DelayWork::
    push hl
    ldh a, [rDIV]
    ldh [hDelayDiv], a
    ld a, [wDxSetup]
    and a
    call nz, SetupWork          ; (its time goes to hDebt, and hDelayDiv starts after it)
    ld a, [wDxInitDone]
    cp $A5
    jr nz, .count

    ; not while the setup's time is being paid off: those rounds are down to 1 and couldn't
    ; give the slice back
    ldh a, [hDebt]
    ld l, a
    ldh a, [hDebt + 1]
    or l
    jr nz, .count
    ld a, [wDxPortrait]
    and a
    jr nz, .idle
    ldh a, [hWalk]
    bit 2, a
    jr nz, .idle

    ; no idle work: the round's DX time is known, so the count leaves it out exactly (DIV's
    ; steps would round it, and would count a VBlank that came in here, which is the round's);
    ; it is made a whole number of rounds, DELAY_PLAIN
    push hl
    pop hl
    nop
    nop
    ld de, $06D6 - DELAY_PLAIN
    pop hl
    ret

.idle:
    ld a, 1
    ldh [hDelayMode], a
    ld b, DX_PORTRAIT_BANK
    ld de, PortraitIdle
    call FarCall
    ldh a, [hWalk]
    bit 2, a
    jr z, .done
    ld b, DX_OVL_BANK           ; the portrait's overlays, in the slice too
    ld de, OvlRefresh
    call FarCall
.done:
    xor a
    ldh [hDelayMode], a

    ; RepayDelay rounds down: over a slice this long it leaves most of a DIV step unpaid
    ld hl, hDelayDiv
    dec [hl]
.count:
    ld a, $D6
    ldh [hDelayCount], a
    ld a, $06
    ldh [hDelayCount + 1], a
    ldh a, [hDebt]
    ld l, a
    ldh a, [hDebt + 1]
    or l
    call nz, PayDebt
    ldh a, [hDelayDiv]
    ld b, a
    ldh a, [rDIV]
    sub b
    add 2                       ; the hook's own share and the round's VBlank check, and DX's
                                ; share of the round's interrupts (VBlank +41 M, the STAT hook)
    ld hl, hDelayCount
    call RepayDelay
    pop hl
    ret

VBlankWork:
    ; a picture the game is copying into the portrait: when known, its recolored copy goes in now
    ldh a, [hCopyNew]
    and a
    jr z, .picture
    ld a, [wDxPortrait]
    and a
    jr z, .picture
    ld b, DX_PORTRAIT_BANK
    ld de, PortraitVBlank
    call FarCall
.picture:
    xor a
    ldh [hOamHeld], a
    ldh a, [hPicLen]
    and a
    call nz, PictureWhenReady
    call SyncPalettesVBlank     ; If BGP changed, uploads 128B palettes (~1300T) and sets carry
    ret c
    ld a, [wDxSwap]
    and a
    jp nz, ColorOAM             ; the title's overlays
    call QuickSprites
    call OamChanged
    ret z

    ; the game hasn't reached its wait for this VBlank (it is mid-frame): the hardware keeps last
    ; frame's sprites and these get their colors in the game's idle time, unless that was so
    ; last VBlank too (the game may be in a long sequence that doesn't wait the usual way)
    ld a, [wVblankCame]
    and a
    jr z, .waited
    ldh a, [hWalk]
    and $20
    swap a
    rrca
    inc a
    ld b, a                     ; (Quick Picross's take longer: there, twice)
    ldh a, [hOamHeldLast]
    cp b
    jr c, .held
    ld hl, sp + 19              ; (nor while the game is at a sprite: that one has its new place and an old tile)
    ld a, [hl]
    cp HIGH(SPRITE_CODE)
    jr nz, .color
.held:
    ld hl, hOamHeldLast
    inc [hl]
    ldh a, [hWalk]              ; (split sprites wait in pages the game doesn't touch, so those go in)
    cpl
    and $80
    ldh [hOamHeld], a
    ret

.waited:
    ldh a, [hWalk]
    bit 5, a
    ret nz                      ; (Quick Picross's take too long for here: its next idle time does the next ones)
.color:
    ldh a, [hWalk]
    add a
    call c, SplitOff
    ld a, [wDxLutHi]
    and a
    call nz, EarlyScroll
    xor a
    ldh [hOamHeldLast], a
    ldh [hOamDirty], a
    ldh a, [hWalk]
    and $24
    cp $24                      ; (Mario's Quick Picross)
    jp nz, ColorOAM
    ld a, [wOamNext]
    ldh [hOamSeen], a
    ld b, DX_LINES_BANK
    ld de, QuickVblank
    jp FarCall

; Quick Picross: the last finished list goes in now, ahead of longer work (once a VBlank: QuickDma sets hOamHeld)
QuickSprites:
    ldh a, [hWalk]
    bit 5, a
    ret z
    ldh a, [hOamHeld]
    and a
    ret nz
    ld b, DX_QUICK_BANK
    ld de, QuickDma
    call FarCall
AskLadyPose:
    ld b, DX_LADY_BANK
    ld de, LadyPose
    jp FarCall

; Wario's Quick Picross: the picture, and with it the tiles of the sprites over it
PictureWario:
    call PictureVBlank
    ldh a, [hPicLen]
    and a
    ret nz                      ; (too late in this VBlank)
    ldh a, [hPicSrc + 1]
    cp HIGH(WARIO_TIMEUP)
    ld hl, FaceTilesTimeup
    ld b, DX_FACE_BANK
    jr z, .tiles
    ld hl, FaceTilesClear
    ld b, DX_FACE2_BANK
.tiles:
    ld a, h
    ldh [rHDMA1], a
    ld a, l
    ldh [rHDMA2], a
    ld a, HIGH($8000 + FACE_TILE * 16)
    ldh [rHDMA3], a
    xor a
    ldh [rHDMA4], a
    inc a
    ldh [rVBK], a
    ld c, WARIO_SPRITES - 1
    ld a, b
    call PictureDma
    xor a
    ldh [rVBK], a
    ret

; With the portrait's overlays, a known picture goes in when idle time has put the sprites for
; its tiles in the shadow OAM (this VBlank's DMA shows both), or after PIC_WAIT VBlanks
PictureWhenReady:
    ldh a, [hWalk]
    bit 2, a
    jr z, PictureWario
    ldh a, [hHashPending]
    and a
    jr nz, .wait
    ldh a, [hWalk]
    cp 4
    jr nz, .other
    ld hl, sp + 21              ; (the sprites wait while the game is at one, .waited's way, and the picture with them)
    ld a, [hl]
    cp HIGH(SPRITE_CODE)
    jp z, .hold
    ld a, [wOvlDirty]           ; Easy: a list made but not in the shadow OAM yet goes in now too (.go)
    bit 1, a
    jr nz, .wait
    jr .source

.other:
    bit 5, a
    ld a, [wOvlReady]
    jr z, .list
    ld a, [wPicReady]           ; Quick Picross: the pages that have them
    ld b, a
    ldh a, [OamDma + 1]
    ld c, a
    and b
    cp c
    jr nz, .wait
.list:
    and a
    jr z, .wait
.source:
    ld hl, wOvlPicSrc
    ldh a, [hPicSrc]
    cp [hl]
    jr nz, .wait
    inc l
    ldh a, [hPicSrc + 1]
    cp [hl]
    jr nz, .wait

.go:
    call PictureVBlank
    ldh a, [hPicLen]
    and a
    jr nz, .hold                ; (too late in this VBlank)
    ld [wOvlWait], a
    ld [wOvlPicSrc], a
    ld [wOvlPicSrc + 1], a

    ; its sprites have to come in this VBlank too, so Easy's aren't held for a game in mid-frame
    ldh a, [hWalk]
    cp 4
    ret nz
    ld a, 1
    ldh [hOamHeldLast], a
    ld a, [wOvlReady]
    and a
    ret nz
    inc a
    ldh [hOamDirty], a
    ret

.wait:
    call QuickSprites           ; (Quick Picross: the last list first, as what comes now can take until line 0)
    ld a, [wDxPortGeneric]
    cp 2
    jr nz, .unwaited

    ; the wink and the time-up come while the game is busy, with no idle time: as their sprites are known, a VBlank
    ; each looks them up, builds their list and puts it in with the picture
    ldh a, [hHashPending]
    and a
    ld b, DX_PORTRAIT_BANK
    ld de, PictureHashes
    jp nz, FarCall
    ld hl, wOvlDirty
    bit 1, [hl]
    res 1, [hl]
    ld b, DX_OVLE_BANK
    ld de, OvlBuild
    jr nz, .build
    ldh a, [hWalk]
    bit 5, a
    jr nz, .quick_list          ; (it goes in with the next DMA)
    ld de, OvlEmit
    call FarCall
    ld a, [wOvlReady]
    and a
    jr nz, .go
    jr .limit

.build:
    call FarCall
.hold:
    ; the new sprites come out with the picture: the hardware keeps the last frame's in this VBlank
    pop hl                      ; out of VBlankWork
    ldh a, [hWalk]
    bit 5, a
    jr nz, .quick
    ld a, 1
    ldh [hOamHeld], a
    ret

.quick:
    ldh a, [hOamHeld]           ; (Quick Picross's last finished list goes in now, or did in QuickSprites)
    and a
    ret nz
    jp AskLadyPose

.unwaited:
    ld b, DX_WAIT_BANK
    ld de, OvlWaiting
    call FarCall
.limit:
    ld hl, wOvlWait
    inc [hl]
    ld a, [hl]
    cp PIC_WAIT
    ret c

    ; no idle time came: the picture goes in with its cells' own colors, the old overlays out,
    ; until idle time looks its sprites up and builds the list again
    xor a
    ld [wOvlCount], a
    ld [wOvlReady], a
    ld [wOamKeep], a
    ld hl, wOvlDirty
    set 1, [hl]
    ldh a, [hWalk]
    bit 5, a
    jr z, .shadow
    ld a, [wOvlWait]
    cp PIC_WAIT + 1
    jp nc, .go
.quick_list:
    ld b, DX_LINES_BANK
    ld de, QuickVblank
    jr .build

.shadow:
    ld b, BANK(HideOverlays)
    ld de, HideOverlays
    call FarCall
    jp .go

; The game's main loop has finished its frame and waits for VBlank: the sprites' colors and the
; portrait's queued work use that idle time, so the game itself runs as fast as the original
IdleEngine::
    call IdleWork

    ; the game's wait clears the VBlank flag first: one that came on the way back there would be
    ; lost (the game a frame late), so close to VBlank it's waited for here
    ldh a, [rLY]
    cp 143
    ret c
.vblank:
    ld a, [wVblankCame]
    and a
    jr z, .vblank
    ret

IdleWork:
    ld a, [wDxInitDone]
    cp $A5
    ret nz
    ld a, [wDxSwap]
    and a
    ret nz                      ; the title colors its sprites in VBlank
    ldh a, [hWalk]
    add a
    call c, SplitOffLate
    call OamChanged
    jr z, .palettes
    call LinesLeft
    ld b, a
    ldh a, [hWalk]
    and a
    ld a, 14                    ; ColorOAM's worst case, with room to spare
    jr z, .budget
    ldh a, [hWalk]
    and $20
    rrca
    rrca
    rrca
    add QUICK_LINES - 4         ; with Wario's second layers; 4 more on Quick Picross

.budget:
    ld c, a
    ld a, b
    cp c
    ld a, 1
    ldh [hOamDirty], a
    ret c                       ; VBlank does them
    xor a
    ldh [hOamDirty], a
    ldh [hOamHeldLast], a
    call ColorOAM
.palettes:
    ; the game can't change BGP again before this VBlank: whether VBlank has palettes to load
    ld a, [wDxForcePal]
    and a
    jr nz, .vblank_work
    ld a, [wShadowBgp]
    ld b, a
    ld a, [wDxLastBgp]
    cp b
    jr z, .portrait
.vblank_work:
    ld a, 1
    ldh [hOamDirty], a
.portrait:
    ; the rooms' attributes, a half-row at a time while there's time (up to 8 a frame)
    ld b, 8

.lut:
    push bc
    call LinesLeft
    pop bc
    cp 4
    jr c, .lut_done
    push bc
    call LutRefresh
    pop bc
    dec b
    jr nz, .lut
.lut_done:
    ld a, [wDxTheme]
    cp 2
    jr z, .gs
    cp 4
    jr nz, .gs_done
.gs:
    ld b, DX_GAMESEL_BANK
    ld de, GsSides
    call FarCall
.gs_done:
    ldh a, [hWalk]
    bit 2, a
    jr nz, .overlays

.idle_portrait:
    ld b, DX_PORTRAIT_BANK
    ld de, PortraitIdle
    jp FarCall

.overlays:
    ; the portrait's overlays (overlay.asm): a known picture's hashes in, so its slots' sprites
    ; are looked up and in the shadow OAM before the scan goes on
    ldh a, [hHashPending]
    and a
    jr z, .refresh
    ld b, DX_PORTRAIT_BANK
    ld de, PictureHashes
    call FarCall
.refresh:
    call .refresh_overlays
    ld b, DX_SPLIT_BANK
    ld de, OvlSplit
    call FarCall
    call .idle_portrait

    ; and the scan's changes
.refresh_overlays:
    ld b, DX_OVL_BANK
    ld de, OvlRefresh
    jp FarCall

; The sprites in one set again (OvlSplit), once line 47 has shown this frame's second one
SplitOffLate:
    ldh a, [rLCDC]
    add a
    jr nc, SplitOff
    ldh a, [rLY]
    sub 48
    cp 144 - 48
    jr nc, SplitOffLate
SplitOff:
    ld a, HIGH($C000)
    ldh [OamDma + 1], a
    ld a, 4
    ldh [hWalk], a
    ret

; NZ when the shadow OAM has sprites the colors haven't seen: a rebuild, or more of one under way
; (the game adds sprites through wOamNext; a long job mid-build leaves it as it is)
OamChanged:
    ld a, [wOamNext]
    ld b, a
    ldh a, [hOamSeen]
    xor b
    ld b, a
    ldh a, [hOamDirty]
    or b
    ret

; A = whole lines until the next VBlank starts; 0 once a VBlank has come since the game's
; wait began (its flag), so idle work never holds the game past its frame
LinesLeft:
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

; FadeInTramp's way in: HL = the SGB palette base the game passed in DE
ApplyScreenHL::
    ld d, h
    ld e, l
    jp ApplyScreen

; Easy Picross and How to Play: recolor the portrait the game has loaded, a tile at a time
PortraitSetup:
    xor a
    ld [wDxPortGeneric], a
    ld a, [wDxTheme]
    cp 7
    jr z, .on
    cp 1
    jr z, .on
    cp 19                       ; Quick Picross
    jr z, .on
    cp 20
    ret nz

    ; Wario's: his own picture, put in now. Idle time colors the clock's lines in its bottom row
    ld a, 1
    ld [wDxPortrait], a
    ld b, DX_PORTRAIT_BANK
    ld de, PortraitStart
    call FarCall
    ld a, $1A
    ldh [hScan], a
    ld a, 6
    ldh [hForce], a
    ld b, DX_PORTRAIT_BANK
    ld de, PortraitWario
    call FarCall
    ld hl, PictureDataWario
    ld de, PORTRAIT_FIRST
    ld bc, (DX_PICDATA_BANK << 8) | 23
    xor a
    ldh [hPicLen], a
    inc a
    call GdmaAll
    ld hl, WarioBottom
    ld de, PORTRAIT_FIRST + 23 * 16
    ld bc, (DX_DESK_BANK << 8) | 6
    ld a, 1
    jp GdmaAll

.on:
    ld a, 1
    ld [wDxPortrait], a
    ld b, DX_PORTRAIT_BANK
    ld de, PortraitStart
    call FarCall

    ; its 29 tiles into the buffer (where tiles $80-$9F would sit), recolored there, then out
    ld hl, PORTRAIT_FIRST
    ld de, wSetupBuf + LOW(PORTRAIT_FIRST)
    ld bc, (29 * 4 << 8) | 29
    push bc
    call ReadVram
    pop bc
.tile:
    ld b, 15
    call Room
    ld a, 2
    ldh [rSVBK], a
    push bc
    call StubPortTile
    jr z, .done
    ld b, DX_PORTRAIT_BANK
    ld de, PortraitNext
    call FarCall
.done:
    pop bc
    ld a, 1
    ldh [rSVBK], a
    dec c
    jr nz, .tile
    ld hl, wSetupBuf + LOW(PORTRAIT_FIRST)
    ld de, PORTRAIT_FIRST
    ld bc, (DX_ENGINE_BANK << 8) | 29
    ld a, 1
    jp GdmaAll

; A = VRAM bank, HL = 18 rows of 20 bytes in the title maps' bank: into the 32-wide map at $9800
TitleRows:
    push hl
    ld hl, rSVBK
    ld [hl], 2
    ld [StubRowVbk + 1], a
    ld [hl], 1
    pop hl
    ld de, $9800
    ld c, 18

.row:
    ld b, 6
    call Room
    ld a, 2
    ldh [rSVBK], a
    call StubRow
    ld a, 1
    ldh [rSVBK], a
    dec c
    jr nz, .row
    ret

; VBlank: the swapped palettes back to their colors for the top of the screen
RestoreTopPal:
    ld a, [wDxSwap]
    and a
    ret z
    ld b, DX_PAL_BANK
    ld de, RestoreTopPalFar
    jp FarCall

; Wario's walking screens (his map, theme 6, and the rooms when he walks them) and his credits, and Mario's (his map,
; theme 5, the rooms and the study room): their tiles come from VRAM bank 1 in two layers (see layers.asm)
WalkSetup:
    xor a
    ldh [hWalk], a
    ldh [hOvlAdd], a
    ld [wOvlDirty], a
    ld a, [wDxTheme]
    cp 7
    jp z, .portrait
    cp 1
    jp z, .portrait
    cp 19
    jp z, .portrait
    cp 10
    jp z, .globe
    cp 20
    jp z, .desk
    cp 17
    jp z, .credits
    cp 18
    jp z, .credits_m
    cp 23
    jp nc, .figure
    cp 6
    jr z, .wario_map
    cp 5
    jr z, .mario_map
    ldh a, [hCharObj]
    cp 2
    jr z, .wario
    dec a
    ret nz

    ld a, 1
.mario_walk:
    ldh [hWalk], a
.mario_tiles:
    ld a, HIGH(SprTitleL)
    ld [wDxSprHi], a
    ld a, MARIO_OVL
    ldh [hOvlAdd], a
    ld hl, WalkTilesM
    ld de, $8000
    ld bc, (DX_MWALK_BANK << 8) | ($300 / 16)
    ld a, 1
    call GdmaAll
    ld hl, WalkLayersM
    ld de, $8000 + LAYER_TILE * 16
    ld bc, (DX_MWALK2_BANK << 8) | ($300 / 16)
    call .copied
    ld hl, WaveTilesM
    ld bc, (DX_DESK_BANK << 8) | 9
    call .wave
    ld hl, WaveLayersM
    ld c, 7
    jr .wave_layers

.mario_map:
    ld a, 9                     ; bit 3: the maps, where each second layer goes right after its sprite
    jr .mario_walk
.wario_map:
    ld a, 9
    jr .wario_walk
.wario:
    ld a, 1
.wario_walk:
    ldh [hWalk], a
    ld a, HIGH(SprWalkW)
    ld [wDxSprHi], a
    ld hl, WalkTilesW
    ld de, $8000
    ld bc, (DX_WALK_BANK << 8) | ($300 / 16)
    call GdmaAll
    ld hl, WalkLayersW
    ld de, $8000 + LAYER_TILE * 16
    ld bc, (DX_WALK_BANK << 8) | ($300 / 16)
    call .copied
    ld hl, WaveTilesW
    ld bc, (DX_WAVE_BANK << 8) | 9
    call .wave
    ld c, 8                     ; (WaveLayersW comes right after)

.wave_layers:
    ld b, DX_WAVE_BANK
    ld de, $8000 + (WAVE_TILE + 1 + LAYER_TILE) * 16
    jp .copied
.wave:
    ld de, $8000 + WAVE_TILE * 16
    jp .copied

.figure:
    ; a big figure's screen, or DATA SELECT: sprites draw the colors that the cells' palettes leave out
    ; (FigureSprites), listed in WRAM for ColorOAMLayers
    sub 23
    cp 4
    ret nc
    ld hl, FigureSprites - 7
    ld de, 7
    inc a

.skip:
    add hl, de
    dec a
    jr nz, .skip
    ld a, [hl+]
    ld c, a
    ld a, [hl+]
    ld b, a
    ld a, [hl+]
    ldh [hCharObj], a
    push hl
    ld hl, wRoomLut
    ld a, l
    ldh [hAnchors], a
    ld a, h
    ldh [hAnchors + 1], a
    ld a, [bc]
    inc bc
    ld e, a
    ld [hl+], a

.sprite:
REPT 4
    ld a, [bc]
    inc bc
    ld [hl+], a
ENDR
    dec e
    jr nz, .sprite
    ldh a, [hCharObj]
    cp DATASEL_OBJ
    jr nz, .listed
    ld b, 16
    call Room
    ld b, DX_ROOM_BANK
    ld de, FileWords
    call FarCall
.listed:
    ld a, HIGH(SprFigure)
    ld [wDxSprHi], a
    ld a, 2
    ldh [hWalk], a
    pop hl
    ld a, [hl+]
    ld b, a
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld d, a
    ld a, [hl]
    and a
    ret z
    ld c, a
    ld h, d
    ld l, e
    ld de, $8000 + FIGURE_TILE * 16
    jp .copied

.credits:
    ; Wario's staff credits (screens $1E-$22; theme 17's others keep SprEnding): his tiles $50-$7F
    ; from VRAM bank 1, their second layers at $D0 on and third ones at $AB and $B4 on
    ld a, [wDxScreenRaw]
    sub $1E
    cp 5
    ret nc
    cp $22 - $1E
    call z, EndCard
    call .cred_table
    ld hl, CredTilesW
    ld de, $8500
    ld bc, (DX_CRED_BANK << 8) | ($300 / 16)
    call GdmaAll
    ld hl, CredLayersW
    ld de, $8500 + CRED_LAYER * 16
    ld bc, (DX_CRED_BANK << 8) | ($300 / 16)
    ld a, 1
    call GdmaAll
    ld hl, CredThirdW
    ld b, DX_MWALK2_BANK

.third:
    push bc
    ld de, $8000 + $AB * 16
    ld c, 2
    ld a, 1
    call GdmaAll
    pop bc
    ld de, $8000 + $B4 * 16
    ld c, 6
    jp .copied

.cred_table:
    ld a, HIGH(SprCredW)
    ld [wDxSprHi], a
    ld a, $11                   ; bit 4: the credits' layers (CredLayers)
    ldh [hWalk], a
    ld a, 1
    ret

.credits_m:
    ; Mario's staff credits (screens $19-$1D; CONFIG, $11, keeps SprEnding): Wario's table and slots
    ; with his own tiles and palettes
    ld a, [wDxScreenRaw]
    sub $19
    cp 5
    ret nc
    cp $1D - $19
    call z, Surprise
    call .cred_table
    ld hl, CredTilesM
    ld de, $8500
    ld bc, (DX_MCRED_BANK << 8) | ($300 / 16)
    call GdmaAll
    ld hl, CredLayersM
    ld de, $8500 + CRED_LAYER * 16
    ld bc, (DX_MCRED2_BANK << 8) | ($300 / 16)
    ld a, 1
    call GdmaAll
    ld hl, SprTitle + $80       ; (all zeros: his third layers are blank)
    ld b, DX_ENGINE_BANK
    jr .third

.portrait:
    ; Mario's portrait (Easy Picross, How to Play, his Quick Picross): its overlay sprites'
    ; tiles in VRAM bank 1, and every slot's sprite to look up (overlay.asm)
    ld a, [wDxTheme]
    cp 19
    ld a, 4
    jr nz, .easy
    ld hl, DeskTilesM
    ld c, DESK_ROW_M
    call .quick
    ld hl, LadyTiles0
    call .cells
    ld a, 1                     ; (standing)
    ld [wLadyShown], a
    ld a, $24
.easy:
    ldh [hWalk], a
    ld hl, wOvlCache
    ld a, $80
    ld b, LAST_OVL_SLOT - FIRST_OVL_SLOT + 1

.unknown:
    ld [hl+], a
    dec b
    jr nz, .unknown
    xor a
    ld [hl+], a                 ; wOvlCount
    ld [hl+], a                 ; wOvlReady
    ld [hl+], a                 ; wOvlPicSrc
    ld [hl+], a
    ld [hl+], a                 ; wOvlWait
    ld [hl], 1                  ; wOvlDirty
    ld a, $A0
    ld [wOvlBase], a
    ASSERT wOvlCount == wOvlCache + LAST_OVL_SLOT - FIRST_OVL_SLOT + 1 && wOvlDirty == wOvlWait + 1

    ; the first picture's sprites, as far as the build knows them, and their list (SetupWork's
    ; ColorOAM puts it in); idle time looks up the rest
    ld b, 8
    call Room
    ld b, DX_REST_BANK
    ld de, OvlStart
    call FarCall
    ld b, 8
    call Room
    ld b, DX_OVLE_BANK
    ld de, OvlBuild
    call FarCall
    ld hl, OvlTilesA
    ld de, $8000 + OVL_TILE * 16
    ld bc, (DX_OVLT_BANK << 8) | OVL_TILES_A
    ld a, 1
IF OVL_TILES_B > 0
    call GdmaAll
    ld hl, OvlTilesB
    ld de, $8000 + (OVL_TILE + OVL_TILES_A) * 16
    ld bc, (DX_OVLT2_BANK << 8) | OVL_TILES_B
ENDC
    jp .copied

.globe:
    ; the study room: walking Mario, and the globe's sprites (layers.asm)
    ld a, LOW(Anchors)
    ldh [hAnchors], a
    ld a, HIGH(Anchors)
    ldh [hAnchors + 1], a
    ld a, 3
    ldh [hWalk], a
    ld hl, GlobeTiles
    ld de, $8000 + GLOBE_TILE * 16
    ld bc, (DX_MWALK2_BANK << 8) | 4
    ld a, 1
    call GdmaAll
    jp .mario_tiles

.desk:
    ; Wario's Quick Picross: his figure at the desk, and the sprites over his portrait
    ld hl, DeskTilesW
    ld c, DESK_ROW_W
    call .quick
    ld hl, WarioCells
    call .cells
    ld a, $20
    ldh [hWalk], a
    ld hl, FaceTilesRest
    ld de, $8000 + FACE_TILE * 16
    ld bc, (DX_MWALK_BANK << 8) | WARIO_SPRITES

.copied:
    ; (all 16-aligned, into VRAM bank 1)
    ld a, 1
    jp GdmaAll

.cells:
    ; HL = the tiles of the map cells behind the lady or Wario
    ld de, $8000 + LADY_TILE * 16
    ld bc, (DX_LADY_BANK << 8) | 12
    call .copied
    ld b, 6
    call Room
    ld b, DX_LADYCELL_BANK
    ld de, LadyCells
    jp FarCall

.quick:
    ; HL = a desk figure's tiles, C of each row: $30 and $40 on, then their second layers ($50 and $60 on)
    ld de, $8300
.desk_row:
    push bc
    push de
    ld b, DX_DESK_BANK
    call .copied
    pop de
    pop bc
    inc d
    ld a, d
    cp $87
    jr nz, .desk_row
    ld b, 20
    call Room
    ld b, DX_QUICKSET_BANK
    ld de, QuickSetup
    jp FarCall

; Mario's surprise (screen $1D): its two rows of base tiles ($06-$09, $16-$19), then their second layers
Surprise:
    ld hl, SurpriseTiles
    ld de, $8060
    call .four
    ld de, $8160
    call .four
    ld de, $8060 + CRED_LAYER * 16
    call .four
    ld de, $8160 + CRED_LAYER * 16
.four:
    ld bc, (DX_MCRED_BANK << 8) | 4
    ld a, 1
    jp GdmaAll

; The letters on the wall of Wario's last scene (screen $22), in black alone: BG tiles $00 and $01 in VRAM bank 1, the
; wall's tile $85 that stands there first, and map row 15's attributes
EndCard:
    ld hl, EndLetters
    ld de, $9000
    ld c, 2
    call .part
    ld de, $8850
    ld c, 1
    call .part
    ld de, $9800 + 15 * 32
    ld c, 1
.part:
    ld b, DX_MWALK2_BANK
    ld a, 1
    jp GdmaAll

TitleColorOAM:
    ld hl, $C000
    ld d, HIGH(SprTitle)
    ld b, OVERLAY_FIRST
.loop:
    ld a, [hl+]
    cp $F0
    ret z
    inc l
    ld e, [hl]
    inc l
    ld a, [hl]
    and $F0
    ld c, a
    ld a, [de]
    bit 4, c
    jr z, .obp0
    or 4
.obp0:
    or c
    ld [hl+], a
    dec b
    jr nz, .loop
    ret

INCLUDE "screen_data.inc"

; ============================================================================
; The setup's helpers that read other ROM banks: their code runs from WRAM bank 2 (StubLoad
; copies it there), so it can switch the bank its data sits in. Interrupts are off throughout.
; ============================================================================
SECTION "setup helpers", ROMX[$7E40], BANK[DX_SETUP_BANK]

StubImage:
LOAD "setup helpers ram", WRAMX[$D500], BANK[2]
StubStart:

; B = bursts at most, C = 16-byte blocks left, HL = source, DE = destination (VRAM): GDMA of up
; to three blocks in each new HBlank. HL, DE and C move on.
StubGdma:
StubBank:
    ld a, 0                     ; (GdmaAll: the source's ROM bank)
    ld [rROMB], a
StubVbk:
    ld a, 0                     ; (GdmaAll: the destination's VRAM bank)
    ldh [rVBK], a

.burst:
    ld a, h
    ldh [rHDMA1], a
    ld a, l
    ldh [rHDMA2], a
    ld a, d
    ldh [rHDMA3], a
    ld a, e
    ldh [rHDMA4], a
    ld a, c
    cp 3
    jr c, .few
    ld a, 3
.few:
    dec a
    ld [.n + 1], a
    ldh a, [rLCDC]
    add a
    jr nc, .n

.m3:
    ldh a, [rSTAT]
    and 3
    cp 3
    jr nz, .m3
.m0:
    ldh a, [rSTAT]
    and 3
    jr nz, .m0
.n:
    ld a, 0                     ; blocks - 1
    ldh [rHDMA5], a
    inc a
    push af
    cpl
    inc a
    add c
    ld c, a
    pop af
    swap a                      ; bytes
    push af
    add l
    ld l, a
    adc h
    sub l
    ld h, a
    pop af
    add e
    ld e, a
    adc d
    sub e
    ld d, a
    ld a, c
    and a
    jr z, .done
    dec b
    jr nz, .burst
.done:
    xor a
    ldh [rVBK], a
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    ret

; HL = a row of 20 bytes in the title maps' bank, DE = its place in the map: five bytes in each
; of four new HBlanks. HL moves on to the next row, DE to the next map row.
StubRow:
    ld a, DX_TITLE_MAP_BANK
    ld [rROMB], a
StubRowVbk:
    ld a, 0                     ; (TitleRows: VRAM bank)
    ldh [rVBK], a
    ld b, 4

.burst:
    ldh a, [rLCDC]
    add a
    jr nc, .now
.m3:
    ldh a, [rSTAT]
    and 3
    cp 3
    jr nz, .m3

.m0:
    ldh a, [rSTAT]
    and 3
    jr nz, .m0
.now:
REPT 5
    ld a, [hl+]
    ld [de], a
    inc e
ENDR
    dec b
    jr nz, .burst
    ld a, e
    add 12
    ld e, a
    jr nc, .same
    inc d
.same:
    xor a
    ldh [rVBK], a
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    ret

; (from bank $14) One record of an RLE map at HL into the buffer at DE: Z at the map's end
StubRle:
    ld a, [hl+]
    and a
    ret z
    bit 7, a
    jr nz, .lit
    ld b, a
    ld a, [hl+]

.run:
    ld [de], a
    inc de
    dec b
    jr nz, .run
    or 1
    ret

.lit:
    and $7F
    ld b, a
.copy:
    ld a, [hl+]
    ld [de], a
    inc de
    dec b
    jr nz, .copy
    or 1
    ret

; Four bytes of the map at HL (VRAM bank 0) into the buffer at DE, in a new HBlank
StubRead:
    ldh a, [rLCDC]
    add a
    jr nc, .now
.m3:
    ldh a, [rSTAT]
    and 3
    cp 3
    jr nz, .m3

.m0:
    ldh a, [rSTAT]
    and 3
    jr nz, .m0
.now:
REPT 4
    ld a, [hl+]
    ld [de], a
    inc e
ENDR
    ret

; (from bank $14) 64 tile IDs at HL through the LUT page in B, in place
StubLook:
    ld e, 16
.look:
REPT 4
    ld c, [hl]
    ld a, [bc]
    ld [hl+], a
ENDR
    dec e
    jr nz, .look
    ret

; C into all 1 KB of the buffer
StubFill:
    ld hl, wSetupBuf
    ld b, 128
.fill:
    ld a, c
REPT 8
    ld [hl+], a
ENDR
    dec b
    jr nz, .fill
    ret

; (PortraitSetup) The next tile (hScan) in the buffer, when it needs no recoloring: the resting
; face's (by its hash) takes its precomputed colors. Z when done; NZ leaves it to PortraitNext.
StubPortTile:
    ldh a, [hScan]
    ld l, a
    ld h, 0
REPT 4
    add hl, hl
ENDR
    ld de, wSetupBuf
    add hl, de
    push hl
    ld de, 0
    ld b, 16

.hash:
    ld a, [hl+]
    ld c, a
    add d
    ld d, a
    ld a, e
    rlca
    xor c
    ld e, a
    dec b
    jr nz, .hash
    ld a, DX_REST_BANK
    ld [rROMB], a
    ldh a, [hScan]
    sub 3
    ld l, a
    ld h, 0
    add hl, hl
    push hl
    ld bc, PortraitRestHash
    call .same
    ld bc, PortraitRestColor
    jr z, .found
    pop hl
    push hl
    ld bc, PortraitHowtoHash
    call .same
    ld bc, PortraitHowtoColor
    jr z, .found
    pop hl
    jr .slow

.same:
    ; Z: BC + HL holds the hash DE
    add hl, bc
    ld a, [hl+]
    cp d
    ret nz
    ld a, [hl]
    cp e
    ret

.found:
    pop hl
REPT 3
    add hl, hl
ENDR
    add hl, bc
    pop bc
    push bc
REPT 16
    ld a, [hl+]
    ld [bc], a
    inc c
ENDR
    ldh a, [hScan]
    add a
    add LOW(hHash)
    ld c, a
    ld a, d
    ldh [c], a
    inc c
    ld a, e
    ldh [c], a
    ldh a, [hForce]
    dec a
    ldh [hForce], a
    ldh a, [hScan]
    inc a
    cp 32
    jr c, .next
    ld a, 3
.next:
    ldh [hScan], a
    xor a
    jr .out
.slow:
    or 1
.out:
    pop hl
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    ret

StubMark:
    db $5A
ENDL
StubImageEnd:
    ASSERT StubImageEnd - StubImage <= wSetupBuf - $D500

; Boot: a Game Boy Color (A was $11, now in B) starts the game with DX's setup state cleared (the
; boot's delays run DelayWork before the game clears WRAM); anything else gets the lockout screen
SECTION "dx boot", ROMX[$7F60], BANK[DX_LOCKOUT_BANK]

BootDx::
    ld a, b
    cp $11
    jp nz, Lockout
    xor a
    ldh [hDebt], a
    ldh [hDebt + 1], a
    ld [wDxSetup], a
    ld [wDxInitDone], a
    ld a, $FE
    ldh [hWinFill], a
    ld a, 2
    ldh [rSVBK], a
    xor a
    ld [StubMark], a
    inc a
    ldh [rSVBK], a
    jp $0150

; The button reset: the last picture stands for the game's 60 delay rounds
SECTION "dx button reset", ROMX[$7FB0], BANK[DX_RESET_BANK]

; The first rounds are the game's own waits for a VBlank instead: a portrait still on its way in needs the idle time in
; those to come in whole, its sprites with it. A round takes a little longer than a frame: SETTLE_REST is the difference
DEF SETTLE      EQU 4
DEF SETTLE_REST EQU 630         ; in 10 cycles

ButtonReset::
    ld sp, $DFFF
    ld [wCurBank], a            ; (this one, from the hook)
    xor a
    ld [wDxSetup], a            ; (a screen not set up yet stays white)
    ldh [hDebt], a
    ldh [hDebt + 1], a
    ldh [hVblDiv], a
    ldh [hDelayMode], a
    inc a
    ldh [hOamDirty], a          ; (the VBlank may have come in the middle of the coloring)
    ei
    ld bc, SETTLE
    call $0701
    ld c, 1 + 60 - SETTLE       ; (B is 0)
    ld de, SETTLE_REST
    call $070D
    ld a, [wDxSwap]
    and a
    jp z, $0233

    ; the title: the game's next two sound calls keep the interrupts off for 8 lines each, so they come right after a
    ; VBlank, before the first palette swap's line
    rst $08
    ld a, 5
    call .sound
    ld a, 1
    ld c, 0
    call .sound
    jp $023F
.sound:
    ; the game's $04A8 past its wait for a line
    push af
    push bc
    push de
    push hl
    ld l, a
    jp $04BB

; The game starts over without clearing work RAM: the engine's state as after power-on
SECTION "dx restart", ROMX[$7FC0], BANK[DX_RESTART_BANK]

Restart::
    xor a
    ld [$4000], a
    ld hl, wOamKeep
    ld b, wDxPortGeneric + 1 - wOamKeep
.wram:
    ld [hl+], a
    dec b
    jr nz, .wram
    ld hl, hHashPending
    ld b, LOW(hOvlAdd) + 1 - LOW(hHashPending)

.hram:
    ld [hl+], a
    dec b
    jr nz, .hram

    ; ERASE ? turns the background off, and a Game Boy Color shows it anyway: its one tile, as blank as after power-on
    ld hl, $9010
    ld b, 16
.tile:
    ld [hl+], a
    dec b
    jr nz, .tile
    ld a, $FE
    ldh [hWinFill], a
    ld a, 1
    ld [wCurBank], a
    ret

SECTION "dx clears", ROMX[$7234], BANK[DX_LINES_BANK]

; (PictureWhenReady.limit) The portrait's old overlays out of the shadow OAM: the bank bit is only theirs there
HideOverlays::
    ld a, [wOvlBase]
    ld l, a
    ld h, HIGH($C000)
.sprite:
    ld a, l
    cp $A0
    ret nc
    inc l
    inc l
    inc l
    bit 3, [hl]
    ret z
    ld a, l
    sub 3
    ld l, a
    ld [hl], 0
    add 4
    ld l, a
    jr .sprite

; The shadow-OAM clear while the screen is off (OamClearTail, by a jp FarCall with the caller's BC and DE pushed; HL =
; the first byte): the game's own time, 7 cycles a byte from HL to $C0FF, the kept overlays' slots read, not cleared.
; The way here costs about OAM_OFF_SKIP bytes' time, so the reads start that many bytes later.
OamClearOff::
    ld a, [wOamKeep]
    xor $A0
    sub l
    jr c, .read
    jr z, .read
    ld b, a
    ld a, $F0

.clear:
    ld [hl+], a
    nop
    dec b
    jr nz, .clear
.read:
    ld a, l
    add OAM_OFF_SKIP
    ld l, a

.loop:
    ld a, [hl+]
    bit 0, h
    jr z, .loop
    xor a
    ld [wOamNext], a
    inc a
    ldh [hOamDirty], a

    ; FarCall's return and saved bank stay on top; the caller's DE and BC come off from under them
    pop hl
    pop af
    pop de
    pop bc
    push af
    push hl
    ret

    ASSERT @ <= $7400

SECTION "dx themes", ROMX[$7E40], BANK[DX_THEME_BANK]

; HL = the SGB palette base, C = the screen: wDxTheme
ThemeOf:
    ld d, h
    ld e, l
    call ResolveTheme
    ld [wDxTheme], a
    ret

; ============================================================================
; ResolveTheme: map (C = screen ID, DE = SGB pal base) -> theme index 0..28
;   0: Title ($00)
;   1: How To Play ($01)
;   2: Game Select Mario ($03 with D=0)
;   3: Options / Slate ($03 with DE=$01B8)
;   4: Game Select Wario ($04)
;   5: Overworld Mario ($05; $15 unless DE=$00D8)
;   6: Overworld Wario ($06; $16 unless DE=$0128)
;   7: Easy Picross 15x15 Gameplay ($07)
;   8: Mario 2x2 Quadrant Gameplay ($08..$0B with D=$00)
;   9: Wario 2x2 Quadrant Gameplay ($08..$0B with D=$01)
;  10: Easy Study Room ($0E, LUT)
;  11: Stage Room Forest ($0F, E=$E8, LUT)
;  12: Stage Room Desert/Sunset ($0F, E=$F8, LUT)
;  13: Stage Room Cave/Mountain ($0F, E=$08, LUT)
;  14: Stage Room Wario Dungeon ($0F, E=$18, LUT)
;  15: Stage Room Wario Castle ($0F, E=$28, LUT; and Wario's treasure chamber, $16 with E=$28)
;  16: Stage Room Pyramid/Temple ($0F default / E=$D8, LUT; and Mario's treasure chamber, $15
;      with E=$D8)
;  17: Wario's staff credits ($1E..$22)
;  18: Mario's staff credits ($19..$1D)
;  19: Quick Picross, Mario's ($12, E=$98)
;  20: Quick Picross, Wario's ($12, E=$A8)
;  21: Nintendo / Jupiter Intro Logo ($14)
;  22: Title once Wario is unlocked ($00, wWarioUnlocked non-zero)
;  23: Wario's How to Play ($10)
;  24: Mario's STAGE CLEAR!! ($17)
;  25: Wario's STAGE CLEAR!! ($18)
;  26: DATA SELECT ($02)
;  27: The "game saved" message and ERASE ? ($13): theme 21's colors
;  28: CONFIG ($11): theme 18's colors, with its second map ($9C00) colored as the first
; ============================================================================
ResolveTheme:
    ld a, c
    cp $00
    jp z, .t0
    cp $01
    jp z, .t1
    cp $02
    jp z, .t26
    cp $03
    jr z, .chk_03
    cp $04
    jp z, .t4
    cp $05
    jp z, .t5
    cp $06
    jp z, .t6
    cp $07
    jp z, .t7
    cp $0C
    jr c, .chk_gp               ; $08..$0B -> Mario or Wario 2x2 gameplay
    cp $0E
    jp z, .t10
    cp $0F
    jr z, .chk_0f
    cp $10
    jr z, .t23
    cp $11
    jp z, .t28                  ; CONFIG
    cp $12
    jr z, .chk_12
    cp $13
    jp z, .t27
    cp $14
    jp z, .t21
    cp $15
    jp z, .chk_15
    cp $16
    jp z, .chk_16
    cp $17
    jr z, .t24
    cp $18
    jr z, .t25
    cp $1E
    jr c, .t18                  ; $19..$1D Mario endings
    jr .t17                     ; $1E..$22 Wario endings

; STAGE CLEAR!! and Wario's How to Play: their figures' tiles and colors (build.py FIGURE_RECORDS)
.t23:
    ld a, 23
    ret
.t26:
    ld a, 26                    ; DATA SELECT
    ret
.t24:
    ld a, 24
    ret
.t25:
    ld a, 25
    ret

.chk_03:
    ld a, d
    and a
    jr z, .t2
    ld a, 3
    ret

.chk_gp:
    ld a, d
    and a
    jr nz, .t9
    ld a, 8
    ret

.t9:
    ld a, 9
    ret

.chk_0f:
    ld a, e
    cp $E8
    jr z, .t11
    cp $F8
    jr z, .t12
    cp $08
    jr z, .t13
    cp $18
    jr z, .t14
    cp $28
    jr z, .t15
    ld a, 16
    ret

.chk_12:
    ld a, e
    cp $A8
    jr z, .t20
    ld a, 19
    ret

.t0:
    ; wWarioUnlocked ($DF4F): 0 = silhouette title (theme 0), non-zero = the full Wario title (theme 22)
    ld a, [$DF4F]
    and a
    jr nz, .t22
    xor a
    ret

.t22:
    ld a, 22
    ret
.t1:  ld a, 1
      ret
.t2:  ld a, 2
      ret
.t4:  ld a, 4
      ret
.t5:  ld a, 5
      ret
.t6:  ld a, 6
      ret
.t7:  ld a, 7
      ret
.t10: ld a, 10
      ret
.t11: ld a, 11
      ret
.t12: ld a, 12
      ret
.t13: ld a, 13
      ret
.t14: ld a, 14
      ret
.t15: ld a, 15
      ret
.t17: ld a, 17
      ret
.t18: ld a, 18
      ret
.t20: ld a, 20
      ret
.t21: ld a, 21
      ret
.t27: ld a, 27
      ret
.t28: ld a, 28
      ret

; the treasure chambers past Mario's and Wario's last rooms, with their big puzzle (the sphinx's
; on Mario's side): the last room's tiles and SGB colors, so that room's colors (the overworld
; map's attributes were all over them)
.chk_15:
    ld a, e
    cp $D8
    jp nz, .t5
    ld a, 16
    ret

.chk_16:
    ld a, e
    cp $28
    jp nz, .t6
    ld a, 15
    ret

; The title's split handler at line 47: arm LYC for the first palette swap
TitleSplitEngine::
    ld a, [wDxSwap]
    and a
    ret z
    xor a
    ld [wDxSwapIdx], a
    ld a, [wDxStep]
    add HIGH(wDxSwapList)
    ld h, a
    ld l, LOW(wDxSwapList) + 1
    ld a, 2
    ldh [rSVBK], a
    ld b, [hl]
    ld a, 1
    ldh [rSVBK], a
    ld a, b
    ldh [rLYC], a

    ; this frame's swaps come out of the game's delay loop if it's running (its fades; the
    ; original has none): the loop's count (DE, on the stack) less what they and this take, and
    ; what the round hasn't got left from the next round (hDebt)
    ld hl, sp + 14              ; where the interrupt came from (past FarCall's two words)
    ld a, [hl+]
    sub $0D
    cp $08
    jr nc, .setup
    ld a, [hl]
    cp $07
    jr nz, .setup
    ld a, [wDxTheme]
    cp 22
    ld bc, TITLE_REPAY_UNLOCKED
    jr z, .repay
    ld bc, TITLE_REPAY_LOCKED
.repay:
    ld hl, sp + 8
    ld a, [hl+]
    ld e, a
    ld a, [hl-]
    ld d, a
    ld a, e
    sub c
    ld c, a
    ld a, d
    sbc b
    ld b, a
    jr c, .short
    or c
    jr z, .short
    ld [hl], c
    inc hl
    ld [hl], b
    ret

.short:
    ; the round keeps 1 and hDebt takes 1 - (count - cost)
    ld a, 1
    ld [hl+], a
    xor a
    ld [hl], a
    ld a, 1
    sub c
    ld c, a
    ld a, 0
    sbc b
    ld b, a
    ldh a, [hDebt]
    add c
    ldh [hDebt], a
    ldh a, [hDebt + 1]
    adc b
    ldh [hDebt + 1], a
    ret

.setup:
    ; or the screen's setup: Room took this and leaves its time out, so all of it goes to hDebt
    ld a, [hl-]
    cp HIGH(RoomBack)
    ret nz
    ld a, [hl]
    cp LOW(RoomBack)
    ret nz
    ld a, [wDxTheme]
    cp 22
    ld bc, TITLE_REPAY_UNLOCKED
    jr z, .owe
    ld bc, TITLE_REPAY_LOCKED
.owe:
    ldh a, [hDebt]
    add c
    ldh [hDebt], a
    ldh a, [hDebt + 1]
    adc b
    ldh [hDebt + 1], a
    ret


; VBlank on the title: the palettes the swaps change (all but BG3) back to the fade step's
; colors, from the theme's table (UploadPalettesFast's source)
SECTION "title top pals", ROMX[$416E], BANK[DX_PAL_BANK]

RestoreTopPalFar:
    ld a, [wDxPalLo]
    ld l, a
    ld a, [wDxPalHi]
    ld h, a
    ld a, [wDxStep]
    ld d, a
    ld e, 0
    srl d
    rr e
    add hl, de                  ; + step * 128
    ld c, LOW(rBCPD)
    ld a, $80
    ldh [rBCPS], a
REPT 24
    ld a, [hl+]
    ldh [c], a
ENDR
    ld a, $A0
    ldh [rBCPS], a
    ld a, l
    add 8
    ld l, a
REPT 32
    ld a, [hl+]
    ldh [c], a
ENDR
    ret

    ASSERT @ <= $4200
