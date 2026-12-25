; Picross 2 DX (EN) - hooks into original ROM and Bank 0 trampolines ($3734).

INCLUDE "common.inc"
INCLUDE "banks.inc"

SECTION "header CGB flag", ROM0[$0143]
    db $C0                      ; Game Boy Color only

; Entry $0100..$0103: save boot model A ($11 on CGB/GBA) in B, jump to BootCheck0
SECTION "entry hook", ROM0[$0100]
    ld b, a
    jp BootCheck0

; rst $00, where nothing but a crash goes: the original starts over at $0100, whose A only holds the model at power-on
SECTION "rst 0", ROM0[$0000]
    di
    ld b, $11
    jp BootCheck0
    ASSERT @ <= $0008, "rst $00 runs into the wait for VBlank"

; The game's SGB check ($300F: packets and two waits, about 8 frames) runs as on the original, so
; the boot takes the original's time; its answer is always "no SGB" (no border, no SGB palettes)
SECTION "sgb check", ROM0[$01D8]
    call $300F
    xor a
    ld [wSgbFlag], a
    nop
    nop
    nop                         ; (as long as the original's rl/and/jr z)
    jr $01E7

; A + B + SELECT + START: the game's VBlank returns into $022A, with interrupts on. The original keeps its stack at
; $FFFE here, over HRAM the engine uses
SECTION "button reset", ROM0[$022A]
    di
    ld a, BANK(ButtonReset)
    ld [rROMB], a
    jp ButtonReset
    ASSERT @ == $0233, "the reset runs into the sound's end"

; and its second start, with the screen just switched off (the original's bank switches and stack are in here)
SECTION "restart", ROM0[$0263]
    ld sp, $DFFF
    ld a, BANK(Restart)
    ld [rROMB], a
    call Restart
    ld a, 1
    ld [rROMB], a
    nop
    nop
    ASSERT @ == $0275, "the restart runs into the game's own"

; ERASE ? (SELECT + UP + LEFT held as the game starts) fades in with a stage room's screen ID, and its letters would get
; walking Mario's colors: the "game saved" message's plain ground instead
SECTION "erase screen id", ROM0[$289C]
    db $13

; VBlank $0301..$0306: run Picross 2's VRAM transfer ($0915) at the very start of VBlank so LY=0..3 never drops
; VRAM writes on heavy gameplay frames, then palette sync / ColorOAM + OamDma
SECTION "vblank oam hook", ROM0[$0301]
    call VBlankOamTramp
    nop
    nop
    nop

; VBlank $0321..$032C (12 bytes): skip DMG BGP/OBP0/OBP1 writes (handled at the start of VBlank).
; The STAT write below raises a STAT interrupt on a DMG (its STAT-write quirk), which the game's
; LYC counter (wStatCount) relies on (How to Play's roulette speed); the CGB doesn't, so request it.
SECTION "vblank pal hook", ROM0[$0321]
    ld hl, wGameScx
    ldh a, [rIF]
    or $02
    ldh [rIF], a
    nop
    nop
    nop

; The game's VBlank tails (without and with its music) end in 30 nops: in the same 30 cycles they look for a repay the
; engine left (hVblDiv, TailRepay). They go back at the start of a line, where code that had found an HBlank can still
; write. The portrait's sprites delay the HBlanks, so there the tail waits for one, or the menus lose a digit's write
SECTION "vblank tail (no music)", ROM0[$0380]
VblTailQuiet:
    nop
    nop
    nop
VblTail:
    push af
    ldh a, [hVblDiv]
    and a
    jr nz, VblRepay
    ldh a, [hWalk]
    and 4
    jr nz, .portrait
    pop af
    push af
    pop af
    reti

.portrait::
    ldh a, [rSTAT]
.looked::
    and 3
    jr nz, .portrait
    pop af
    reti

StatLent:
    jp LateStat                 ; Quick Picross with slots lent (quick.asm)
    ASSERT @ <= $039E, "the tail runs into the music's way back"

SECTION "vblank tail (music)", ROM0[$03AB]
VblTailMusic:
    jr VblTail                  ; (as long as the other's nops; interrupts are on here, so its reti is a ret)

VblRepay:
    di
    push bc
    push de
    push hl
    ld b, DX_ENGINE_BANK
    ld de, TailRepay
    call FarCall
    pop hl
    pop de
    pop bc
    pop af
    reti
    ASSERT @ <= $03BE, "the tail runs into the line interrupt's"

; The line interrupt's tail, 40 nops: on the portrait's screens it's the shorter way, as a tile's bytes were lost at
; line 47 (the game's copy may have seen HBlank just before the interrupt, and writes when this returns). From $0402 on
; there have to be nops up to the reti, as the game itself returns into $0406 between the parts of a 30x30 puzzle
SECTION "stat entry", ROM0[$03CA]
    ; the game's own way in, in its 51 cycles, with a shorter one for Quick Picross's color changes (quick.asm)
    push af
    ldh a, [hWalk]
    bit 5, a
    jp nz, LineStat
    push bc
    push de
    push hl
StatGame::
    ld a, [$C337]
    add a
    add LOW($041D)              ; (the game's table of handlers)
    ld l, a
    ld h, HIGH($041D)
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    call StatHandler
    ASSERT @ == $03E4, "the handlers return to the game's code"

SECTION "stat handler", ROM0[$004B]
StatHandler:
    nop
    nop
    nop
    inc de
.jump::
    jp hl
    ASSERT @ <= $0050

SECTION "stat tail", ROM0[$03F3]
StatTail:
    ldh a, [hWalk]              ; (the interrupted AF is still on the stack)
    and ~$20                    ; Quick Picross as Easy
    cp 4
    jr z, VblTail.looked        ; (4 has none of the bits it looks at: the way out)
    add a
    jr c, StatSplit
    add a
    jr c, StatLent
    pop af
    ASSERT @ <= $0402
REPT 25
    nop
ENDR
    reti
    ASSERT @ <= $041D, "the line interrupt's tail runs into its table"

; (the nops of the VBlank's old tail)
SECTION "stat split", ROM0[$03BE]
StatSplit:
    ldh a, [rLY]                ; (the handler comes at line 0 too)
    cp 47
    ld a, HIGH(wSplitRest)
    call nc, OamDma + 2
    jr VblTail.portrait
    ASSERT @ <= $03C9

; Every screen change: FadeIn (C = the screen, DE = its SGB palette base)
SECTION "fadein hook", ROM0[$0512]
    call FadeInTramp
    nop
    nop
    nop
    nop

; Title split handler: the STAT table's handler 1 (the game's $0A74) is its entry (each extra
; LYC line the title arms is a swap); $0A95 comes after the game's LCDC switch at line 47 (arm
; the first swap line)
SECTION "title stat entry", ROM0[$041F]
    dw TitleStat

SECTION "title split hook", ROM0[$0A95]
    jp TitleSplit

; The game's delay loop (about a frame of counting per round, BC rounds): its count comes from
; DelayWork, which does DX's idle work first and repays the time it took
SECTION "delay hook", ROM0[$070A]
    call DelayHook

; rst $08, the game's wait for VBlank: its main loop is done with the frame
SECTION "frame wait hook", ROM0[$000D]
    call IdleHook

; rst $28, $30 and $38 are unused (zeros that would run into the VBlank vector)
SECTION "idle hook", ROM0[$0024]

; DX work that fits before VBlank goes here, not in VBlank; if VBlank came meanwhile, the
; game's wait is already over (the flag is cleared first, as the game's wait does)
IdleHook:
    xor a
    ld [wVblankCame], a
    push bc
    push de
    ld b, DX_ENGINE_BANK
    ld de, IdleEngine
    call FarCall
    pop de
    pop bc
    ld hl, wVblankCame
    ld a, [hl]
    and a
    ret z
    add sp, 2
    ret

    ASSERT @ <= $0040, "the idle hook runs into the VBlank vector"


; The game's tile copy (A = bank, HL = source, DE = VRAM, BC = length): portrait pictures
SECTION "portrait copy hook", ROM0[$063D]
    jp PortraitCopyHook

; The stage rooms' scroll: a column of 20 tiles (three bytes each at $D5D1, the tile first) or a row of 24 into the map
; at DE, a tile in each HBlank, from the game's main loop. Each tile's attribute goes in with it (wRoomLut)
MACRO ROOM_TILE
.next:
    ldh a, [rSTAT]
    and 3
    jr z, .next
.hblank:
    ldh a, [rSTAT]
    and 3
    jr nz, .hblank
    ld a, [hl+]
    ld [de], a
    inc hl
    inc hl
    ld c, a
    ld b, HIGH(wRoomLut)
    di                          ; (interrupts must find VBK = 0)
    ld a, 1
    ldh [rVBK], a
    ld a, [bc]
    ld [de], a
    xor a
    ldh [rVBK], a
    ei
ENDM

MACRO ROOM_TILE_END
.late:
    ldh a, [rSTAT]
    and 3
    jr nz, .late
    ld a, l
    cp LOW($D5D1 + 3 * \1)
    jr nz, .next
    pop bc
ENDM

SECTION "room column", ROM0[$2A83]
RoomColumn:
    push bc
    ROOM_TILE
    ld a, e
    add 32
    ld e, a
    jr nc, .same
    inc d
    res 2, d                    ; ($9C00 on wraps to $9800)
.same:
    ROOM_TILE_END 20
    ret
    ASSERT @ <= $2ABD, "the column runs into the screen-off way out"

SECTION "room row", ROM0[$2AE8]
RoomRow:
    push bc
    ROOM_TILE
    ld a, e                     ; the next column, around the map's 32
    inc a
    xor e
    and 31
    xor e
    ld e, a
    ROOM_TILE_END 24
    ASSERT @ == $2B1A, "the row runs into its ret"

; The hammer as it hits (sprite list 20): a Game Boy draws the sprite furthest left on top, a Game Boy Color the first
; in the list, which put the chisel's round head ($53) over the hammer. The same six sprites, the chisel's head last
SECTION "hammer list", ROMX[$6569], BANK[9]
    db 4, 13, $5A, $10
    db 4, 21, $5B, $10
    db 12, 21, $6B, $10
    db 15, 8, $63, $10
    db 12, 13, $6A, $10
    db 9, 14, $53, $00

SECTION "oam clear hook", ROM0[$068B]
    ld hl, $C000
    jr OamTail.clear

; The kept overlays' slots (OamClearTail) are read, not cleared, in the clear's 12 cycles a byte
OamBurnLoop:
    cp l
    jr c, OamBurnEnd
    jr z, OamBurnEnd
    cp [hl]
    nop
    inc l
    jr OamBurnLoop

    ASSERT @ <= $069A, "the burn runs into the tail hook"

SECTION "oam tail hook", ROM0[$069A]
OamTail:
    ld a, [wOamNext]
    ld l, a
    ld h, HIGH($C000)
.clear:
    jp OamClearTail

OamBurn:
    ld a, $A0
    jr OamBurnLoop

OamBurnEnd:
    jp OamDone

    ASSERT @ <= $06AC, "the tail hook runs into the game's other clear"

; The clear that leaves wOamNext as it is (one frame without sprites in the puzzles): the portrait's overlays have to
; survive it too
SECTION "oam other clear hook", ROM0[$06AC]
    ld a, [wOamNext]
    push af
    call OamTail
    pop af
    ld [wOamNext], a
    ret
    ASSERT @ <= $06BA, "the other clear runs into the code after it"

; The plain VBlank's way to the DMA, a cycle longer (VBlankOamTramp), in the gap after the VBlank vector
SECTION "vblank dma pad", ROM0[$0043]
OamDmaPad:
    nop
    jp OamDma
    ASSERT @ <= $0048, "the pad runs into the STAT vector"

; The boot's bank switch, in the padding after the joypad vector and running on into the title's STAT handler's
; section (its old room in the trampolines went to the screen-off clear below); in one piece it takes the
; old one's time, so the boot's first delay rounds read DIV at the same point
SECTION "boot check", ROM0[$0063]
BootCheck0:
    ld a, BANK(BootDx)
    ld [rROMB], a
    jp BootDx

; Free padding before the header
SECTION "title stat", ROM0[$006B]

TitleStat:
    ; the game's lines (47 switches the window off) go straight on: its write is timed to
    ; that line's HBlank
    ldh a, [rLY]
    cp 60
    jp c, $0A76                 ; the game's handler, after its own read of LY
    ld a, [wDxSwap]
    and a
    jr nz, .swap
    ldh a, [rLY]
    jp $0A76
.swap:
    ld a, 2
    ldh [rSVBK], a
    ld a, [wDxStep]
    add HIGH(wDxSwapList)
    ld h, a
    ld a, [wDxSwapIdx]
    ld e, a
    add a
    ld d, a
    add a
    add a
    add d
    add LOW(wDxSwapList) + 2
    ld l, a
    ld a, [hl+]
    ldh [rBCPS], a
    ld c, LOW(rBCPD)
    ld b, 2
    bit 6, a                    ; a half: two colors in one HBlank
    jr z, .line
    dec b
.line:
    ; called a line early, so the write lands in the entry line's own HBlank however long the
    ; interrupt took to get here
    ldh a, [rLYC]
    inc a
    ld d, a

.wait:
    ldh a, [rLY]
    cp d
    jr c, .wait
.pass:
    ldh a, [rSTAT]
    and 3
    cp 3
    jr nz, .pass

.hblank:
    ldh a, [rSTAT]
    and 3
    jr nz, .hblank
REPT 4
    ld a, [hl+]
    ldh [c], a
ENDR
    dec b
    jr nz, .pass
    inc e
    ld a, e
    ld [wDxSwapIdx], a
    ld l, LOW(wDxSwapList)
    ld a, [hl]
    cp e
    ld a, [wGameLyc]
    jr z, .lyc
    ld a, e
    add a
    ld d, a
    add a
    add a
    add d
    add LOW(wDxSwapList) + 1
    ld l, a
    ld a, [hl]

.lyc:
    ldh [rLYC], a
    ld a, 1
    ldh [rSVBK], a

    ; this interrupt is the title's, not the game's: leave without its counter and HBlank wait
    pop hl
    pop hl
    pop de
    pop bc
    pop af
    reti

; The game's tile copy (A = bank, HL = source, DE = destination): a copy into the portrait's tiles is noted for the
; portrait engine, which VBlank looks up first. Mario's face starts at a line's beginning (CopyAtLine)
PortraitCopyHook:
    ld [wCopyBank], a
    ld a, d
    sub $88
    cp 2
    jp nc, $0640
    ld a, l
    ldh [hCopySrc], a
    ld a, h
    ldh [hCopySrc + 1], a
    ldh [hCopyNew], a           ; (never 0)
    ldh [hOamDirty], a
    ldh a, [rLCDC]
    and e                       ; (bit 7: the LCD is on, and it's Mario's calm or worried face, to $8880)
    jp CopyAtLine

    ASSERT @ <= $0100, "the portrait hook runs into the header"

; Bank 0's way into the engine's banks, in free space
SECTION "bank 0 trampolines", ROM0[$3734]

VBlankOamTramp:
    call $0915                  ; first: the VBlank VRAM queue gets all of VBlank's headroom

    ; most VBlanks the engine has nothing to do. If the game waited for this one, its idle time
    ; already colored the sprites and checked the palettes, and left hOamDirty for anything else
    ; (it stays set on the title)
    ld a, [wVblankCame]
    and a
    jr nz, .busy
    ldh a, [hOamDirty]
    and a
    jr nz, .engine

    ; (the game's VBlank ends waiting for line 0's HBlank, a look every 7 cycles: the paths to
    ; the plain DMA add 21 and 42 cycles to the game's own, a multiple of 7, so that wait still
    ; ends when it would have)
    jp OamDmaPad

.busy:
    ; a rebuild, or sprites added since they were colored
    ld a, [wOamNext]
    ld b, a
    ldh a, [hOamSeen]
    xor b
    ld b, a
    ldh a, [hOamDirty]
    or b
    jr nz, .engine
    ld a, [wShadowBgp]
    ld b, a
    ld a, [wDxLastBgp]
    cp b
    jp z, OamDmaPad
.engine:
    ld b, DX_ENGINE_BANK
    ld de, VBlankEngine
    call FarCall
    ldh a, [hOamHeld]
    and a
    ret nz
    jp OamDma

DelayHook:
    push bc
    ld b, DX_ENGINE_BANK
    ld de, DelayWork
    call FarCall
    pop bc
    ret

; Call DE in bank B (A, B, DE are lost); wCurBank holds B during the call and is restored after
FarCall::
    ld a, [wCurBank]
    push af
    ld a, b
    ld [wCurBank], a
    ld [rROMB], a
    call .go
    pop af
    ld [wCurBank], a
    ld [rROMB], a
    ret

.go:
    push de
    ret


; Rest of the game's handler (the replaced `ld [$c32d], a`), then the first swap line for LYC
TitleSplit:
    ld [wShadowLcdc], a
    ld b, BANK(TitleSplitEngine)
    ld de, TitleSplitEngine
    jp FarCall

; HL = first shadow-OAM byte to hide
OamClearTail:
    ; with the screen off (a load) the game's own time, a byte at a time to $C0FF: the faster
    ; clear brought the menu after the title up a frame early
    ldh a, [rLCDC]
    rla
    jr nc, OamClearOffTramp

    ; up to the title's overlays or the portrait's kept ones, else the 40 sprites' end (the game cleared up to $C0FF)
    ld a, [wOamKeep]
    xor $A0
.clear:
    cp l
    jr c, .done
    jr z, .done
    ld [hl], $F0
    inc l
    jr .clear

.done:
    ; on the portrait's screens the game's time goes on to $A0, as without kept overlays
    ldh a, [hWalk]
    bit 2, a
    jp nz, OamBurn
OamDone:
    xor a
    ld [wOamNext], a
    inc a
    ldh [hOamDirty], a
    ret

OamClearOffTramp:
    ; BC and DE stay the caller's: OamClearOff takes them back off the stack
    push bc
    push de
    ld b, BANK(OamClearOff)
    ld de, OamClearOff
    jp FarCall

; BC bytes from bank A, HL, to DE; back in the engine's bank after
FarCopy::
    ld [rROMB], a
.loop:
    ld a, [hl+]
    ld [de], a
    inc de
    dec bc
    ld a, b
    or c
    jr nz, .loop
.back:
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    ret

; (B, C, DE and HL stay for the game's fade loop right after)
FadeInTramp:
    push bc
    push de
    push hl
    ld h, d
    ld l, e
    ld b, DX_ENGINE_BANK
    ld de, ApplyScreenHL
    call FarCall
    pop hl
    pop de
    pop bc
    ret

; A = the source's bank, C = HDMA5 (the HDMA source and destination are set): a general DMA,
; the CPU halted while it copies, then back to the engine's bank
PictureDma::
    ld [rROMB], a
    ld a, c
    ldh [rHDMA5], a
    jr FarCopy.back

; The game's copy writes four bytes as soon as it sees HBlank, even in its last cycles, and then the fourth is lost: the
; sweat's tile kept two of its pixels. From a line's beginning its first look can't come that late
CopyAtLine:
    add a
    jr nc, .copy
.line:
    ldh a, [rSTAT]
    and 3
    cp 2
    jr nz, .line
.copy:
    jp $0640

    ASSERT @ <= $3800, "bank 0 trampolines run into the game's code"
