; Picross 2 DX (EN) - Quick Picross's sprites (themes 19 and 20). The game alone fills up to 38 of the 40, and the
; portrait's color sprites and the desk figures' second layers want up to 17 more. The game's list is read, and a
; finished one written into one of two pages, whose address the DMA then takes: no half-done list ever shows.
;
; What a finished list leaves out: the lanes' empty tiles (they look like the paper under them; the one next to the big
; numbers covers the small ones, so it stays) and the lids' second set. When it is still too long, the portrait's last
; sprites are lent the slots of sprites below line 48, which get them back in the lines before (LateStat).

INCLUDE "common.inc"
INCLUDE "banks.inc"

DEF LOW_FIRST EQU $A0           ; a page's part for the sprites below line 48, after the hardware's 40
DEF LOW_LAST  EQU $FC
DEF DESK_FIRST EQU $30          ; the desk's figures' tiles
DEF HAMMER_TOP EQU 36 + 16      ; the hammer's Y over the board's top row as it hits,
DEF HAMMER_X EQU 113 + 8        ; and its X over the last lane but one, beside Wario's desk

; The game's sprites, those above (U) or below (L) line 48, until one of the other kind comes. HL = the game's list,
; DE = where they go, B = the page of their palettes
MACRO SPRITES
.sprite\1:
    ld a, [hl+]
    dec a
    cp $EF
    jr nc, .hidden\1
    inc a
    cp 64
    jr \2, .other\1
.put\1:
    ld [de], a
    inc e
    ld a, [hl+]
    ld [de], a
    inc e
    ld a, [hl+]
    ld [de], a
    inc e
    add QUICK_TILE
    ld c, a
    ld a, [bc]
    and a
    jr z, .unlisted\1
    ld [de], a
    ld a, [hl+]
    cp $10
    call nz, .attr

.next\1:
    inc e
IF !STRCMP("\1", "L")
    jr z, .low_full
ENDC
.more\1:
    ld a, l
    cp $A0
    jr c, .sprite\1
    jp .tail\1

.unlisted\1:
    call .lids
    jr z, .next\1
    dec e
    dec e
    dec e
    jr .more\1

.hidden\1:
    ; the game packs its sprites from slot 0: two hidden in a row end them
    inc l
    inc l
    inc l
    ld a, l
    cp $A0
    jp nc, .tail\1
    ld a, [hl]
    dec a
    cp $EF
    jr c, .sprite\1
    jp .tail\1
ENDM

SECTION "quick sprites", ROMX[$6A34], BANK[DX_QUICK_BANK]

; ColorOAM for these screens
QuickOam::
    ldh a, [rLY]
    cp 144
    jr nc, .taken
    xor a
    ld [wQuickTaken], a
.taken:
    ld a, [wQuickShown]
    ldh [OamDma + 1], a         ; (a VBlank before this is done shows the last list again)
    ld b, a

    ; with a waiting picture's sprites in it already, that VBlank has to bring the picture too (it goes to the engine
    ; only when asked)
    ldh a, [hPicLen]
    and a
    jr z, .asked
    ldh a, [hHashPending]
    and a
    jr nz, .asked
    ld a, [wPicReady]
    and b
    cp b
    jr nz, .asked
    ldh [hOamDirty], a
.asked:
    ld a, b
    xor HIGH(wQuickA) ^ HIGH(wQuickB)
    ld d, a
    ld e, 0
    ld hl, wLowEnd
    ld [hl], LOW_FIRST
    ld l, LOW(wLid)
    ld [hl], e
    call LadyPage
    ld [hl], 0                  ; (until she turns up)
    ld hl, $C000
    ld b, HIGH(wSprQuick)
    jr .spriteU

    SPRITES U, nc
.otherU:
    ld c, a
    ld a, e
    ld [wUpEnd], a
    ld a, [wLowEnd]
    ld e, a
    ld a, c
    jr .putL

    SPRITES L, c
.otherL:
    ld c, a
    ld a, e
    ld [wLowEnd], a
    ld a, [wUpEnd]
    ld e, a
    ld a, c
    jp .putU

.low_full:
    ld e, LOW_LAST
    jr .moreL

.attr:
    ; A = the game's attribute: a flip, or OBP0
    ld c, a
    and $10
    ld a, [de]
    jr nz, .obp1
    xor 1
    ld [de], a
.obp1:
    ld a, c
    and $E0
    ld c, a
    ld a, [de]
    or c
    ld [de], a
    ret

.lids:
    ; C = a tile without a palette (+ QUICK_TILE): a lane's without a digit, his lids (the game has them twice), the
    ; lady's first, the hammer's right half, or the chisel's head. Z: goes in
    ld a, c
    cp QUICK_TILE + $7E
    jr c, .no_lid
    ld a, [wLid]
    and a
    jr z, .first
    cp c
    jr c, .in
    jr nz, .out
    ld a, $FF
    ld [wLid], a
.out:
    inc l
    or 1
    ret
.first:
    ld a, c
    ld [wLid], a
.in:
    ld a, [hl+]
    and $E0
    or LID_ATTR

.put_in:
    ld [de], a
    xor a
    ret

.no_lid:
    cp QUICK_TILE + $70
    jr nc, .out
    cp QUICK_TILE + CHISEL_TILE
    jr z, .plain
    cp QUICK_TILE + HAMMER_TILE
    jr z, .hammer
    ldh a, [hWalk]
    bit 2, a
    ld a, c
    jp z, WarioSide
    cp QUICK_TILE + LADY_FIRST
    jp z, LadyList
    cp QUICK_TILE + LADY_FIRST2
    jp z, LadyList
    jr .out

.hammer:
    dec e
    dec e
    dec e
    ld a, [de]
    cp HAMMER_TOP
    jr nz, .whole
    inc e
    inc e
    inc e
    jp HammerSide

.whole:
    inc e
    inc e
    inc e
.plain:
    inc l
    ld a, LANE_ATTR
    jr .put_in

.tailL:
    ld a, e
    ld [wLowEnd], a
    ld a, [wUpEnd]
    ld e, a
.tailU:
    ; Empty sprites count among a line's ten too, so in this order the eleventh on a line has nothing there. What
    ; reaches below line 33 comes first, as slots are lent up to there, and behind lids his eyes come last
    ldh a, [hWalk]
    bit 2, a
    ld hl, wOvlEyes
    ld a, [wOvlCount]
    jr nz, .counted
    ld [hl], WARIO_NOSE
    ld a, WARIO_NOSE + WARIO_COLLAR
    ld [wOvlFirst], a
    ld a, WARIO_SPRITES
    ld [wOvlCount], a
.counted:
    and a
    jr nz, .listed
    ld [hl], a                  ; (no list for now)
    ld [wOvlFirst], a
.listed:
    ld a, [hl]
    add a
    add a
    add LOW(wOvlList)
    ld l, a
    ld h, HIGH(wOvlList)
    push hl
    call PutLayers
    pop hl
    ld a, [wOvlEyes]
    ld b, a
    ld a, [wOvlFirst]
    sub b
    call PutSprites
    push hl
    call PutOffLayer
    pop hl
    ld a, [wLid]
    and a
    push af
    call z, .eyes
    ld a, [wOvlFirst]
    ld b, a
    ld a, [wOvlCount]
    sub b
    call PutSprites
    pop af
    jp z, HammerFirst           ; (always on Wario's side)
    call .eyes
    jp QuickLower

.eyes:
    push hl
    ld hl, wOvlList
    ASSERT wWarioSprites == wOvlList
    ld a, [wOvlEyes]
    call PutSprites
    pop hl
    ret

    ASSERT @ <= $6C00


SECTION "quick layers", ROMX[$6E34], BANK[DX_QUICK_BANK]

; A sprites from HL to DE, as many as there are slots
PutSprites:
    and a
    ret z
    ld b, a
    ld a, $A0
    sub e
    ret z
    rrca
    rrca
    cp b
    jr nc, .sprite
    ld b, a
.sprite:
REPT 4
    ld a, [hl+]
    ld [de], a
    inc e
ENDR
    dec b
    jr nz, .sprite
    ret

; The desk's second layers but one (the pile's tiles $20-$2F come before the desk's in the game's list)
PutLayers:
    xor a
    ld [wPutOff], a
    ld [wPutOffNext], a
    ld h, d
    ld l, 2
    ld b, HIGH(wSprQuick)

.slot:
    ld a, [hl]
    sub DESK_FIRST
    jr c, .next
    cp $20
    ret nc
    add DESK_LAYERS
    ld c, a
    ld a, [bc]
    and a
    jr z, .next
    ld c, a
    bit 4, a                    ; (quick.py PUT_OFF_BIT)
    jr nz, .put_off

.now:
    call PutLayer
.next:
    ld a, l
    add 4
    ld l, a
    cp $A0
    jr c, .slot
    ret

.put_off:
    ld a, [wPutOff]
    and a
    jr nz, .second
    ld a, l
    ld [wPutOff], a
    ld a, c
    ld [wPutOffAttr], a
    jr .next

.second:
    ld a, [hl]
    ld [wPutOffNext], a
    jr .now

; HL = a desk sprite's tile byte (kept), C = its second layer's attribute
PutLayer:
    ld a, e
    cp $A0
    ret nc
    ld a, [hl-]
    dec l
    cp FIST_TILE
    ld a, [hl+]
    jr nz, .y
    add FIST_ROW
.y:
    ld [de], a
    inc e
    ld a, [hl+]
    ld [de], a
    inc e
    ld a, [hl+]
    add DESK_LAYER
    ld [de], a
    inc e
    ld a, [hl-]
    and $E0                     ; the game's flips
    or c
    ld [de], a
    inc e
    ret

; The layer PutLayers left out. While Wario throws a board, the lines above his collar need all ten, so its right side
; (the last sprite so far) gives way to a copy that starts lower
PutOffLayer:
    ld h, d
    ld a, [wPutOffNext]
    cp THROW_TILE
    jr nz, .layer
    ld a, e
    sub 4
    ld l, a
    ld [hl], COLLAR_Y
    inc l
    inc l
    ld [hl], COLLAR_TILE
.layer:
    ld a, [wPutOffAttr]
    ld c, a
    ld a, [wPutOff]
    ld l, a
    and a
    jr nz, PutLayer
    ret

; The sprites below line 48 after the rest (E: their end). Those that find no slot are lent to the last ones before them
QuickLower:
    ld a, [wLowEnd]
    sub LOW_FIRST
    ld c, a
    add e
    sub $A0
    jr nc, .lent
    xor a
.lent:
    cp 4 * MAX_LATE + 1
    jr c, .count
    ld a, 4 * MAX_LATE
.count:
    ld b, a                     ; B, C: bytes lent, and of all of them
    push de
    ld a, d
    and 1
    add LOW(wLateAt)
    ld l, a
    ld h, HIGH(wLateAt)
    ld a, e
    sub b
    ld [hl+], a
    inc l
    ld a, b
    rrca
    rrca
    ld [hl], a
    pop hl
    ld h, d
    ld a, b
    add LOW_FIRST
    ld l, a
    ld a, c
    sub b
    rrca
    rrca
    call PutSprites
    ld h, d
    ld l, e
    ld bc, 4
    jr .hidden

.hide:
    ld [hl], b
    add hl, bc
.hidden:
    ld a, l
    cp $A0
    jr c, .hide

    ; VBlank may come at any of these lines, so the page is what makes the list count: a picture waits for
    ; the one its sprites are in (PictureWhenReady), and the line interrupt is asked for on both sides of
    ; it, as it may be done just now
    ld hl, wPicReady
    ld a, [wOvlDirty]
    and 2                       ; (as in OvlEmit)
    ld a, 0
    jr nz, .late
    ld a, d
    ld [wOvlReady], a
    ld a, [wOvlPicSrc + 1]      ; (0 until a waiting picture's sprites are looked up)
.late:
    or [hl]                     ; once a list has them, the later ones do
    jr z, .no_picture
    ld a, [hl]
    or d
    ld [hl], a
.no_picture:
    ; (as at the start: a VBlank right after the switch)
    ldh a, [hPicLen]
    and a
    jr z, .switch
    ldh [hOamDirty], a
.switch:
    ld a, d
    and 1
    add LOW(wLateCount)
    ld l, a
    ld h, HIGH(wLateCount)
    ld a, [hl]
    and a
    jr z, .page
    ld a, $40
.page:
    ld b, a
    ldh a, [hWalk]
    or b
    ldh [hWalk], a
    call LadyAsk
    ld a, d
    ldh [OamDma + 1], a
    call LadyAsk
    ldh a, [hWalk]
    or b
    ldh [hWalk], a
    bit 6, a
    ret nz
    ld a, d                     ; no slots lent, neither in the last list: the line interrupt has nothing to do
    ld [wQuickShown], a
    ret

; (OvlEmit) The portrait's new list: with time for all of it, or the next idle time does it
QuickEmit::
    ldh a, [rLY]
    cp 144 - QUICK_LINES
    jp c, QuickOam
    cp 144
    jp nc, QuickOam
    ld a, 1
    ldh [hOamDirty], a
    ret

; (QuickSprites) The last finished list into the hardware, and the VBlank's own DMA after that left out
QuickDma::
    call OamDma
    ldh a, [OamDma + 1]
    ld hl, wQuickShown
    ld [hl+], a
    ld [hl], a                  ; (wQuickTaken)
    ldh [hOamHeld], a
    ret

; Per slot of the portrait, its place in the list: his eyes, which go in later; the bottom row, on the desk's
; lines; the mallet, his glove, and the upper rows (0: OvlBuild notes how many that made). In each part, what has only a
; line or two comes last
OvlOrderQuick::
    db LOW(wOvlCache) + 12, LOW(wOvlCache) + 14, LOW(wOvlCache) + 13, LOW(wOvlCache) + 18, LOW(wOvlCache) + 19
    db 0
    db LOW(wOvlCache) + 22
FOR I, 24, 28
    db LOW(wOvlCache) + I
ENDR
    db LOW(wOvlCache) + 23
    db 0
    db LOW(wOvlCache) + 16, LOW(wOvlCache) + 20, LOW(wOvlCache) + 17, LOW(wOvlCache) + 21
    db LOW(wOvlCache) + 10, LOW(wOvlCache) + 11, LOW(wOvlCache) + 15
FOR I, 0, 10
    db LOW(wOvlCache) + I
ENDR
    db 0

    ASSERT @ <= $6FE0


SECTION "quick lady", ROMX[$7A34], BANK[DX_QUICK_BANK]

; HL = where this list notes the lady's pose
LadyPage:
    ld a, d
    and 1
    add LOW(wLadyPose)
    ld l, a
    ld h, HIGH(wLadyPose)
    ret

; Around a list's going out (B, D kept): one with another pose than her map cells show needs the engine in its VBlank
LadyAsk:
    call LadyPage
    ld a, [wLadyShown]
    cp [hl]
    ret z
    ldh a, [hOamDirty]
    or $80
    ldh [hOamDirty], a
    ret

; (.no_lid) A side tile of Wario's (A, C; the page's pose is 0 so far): three of them tell his pose,
; and only the throwing arm shows more than the map cells do. Or one of the hammer's, or the corner of
; the board he throws. Z: goes in
WarioSide:
    cp QUICK_TILE + $58
    jr nc, HammerSide
    cp QUICK_TILE + CORNER_TILE
    jr z, .corner
    sub QUICK_TILE + WARIO_POSE
    cp WARIO_POSES
    jr nc, .out
    cp $34 - WARIO_POSE         ; (in every pose)
    jr z, .out
    push hl
    ld b, a
    call LadyPage
    ld [hl], b
    ld a, b
    ld b, HIGH(wSprQuick)
    pop hl
    dec a
    jr nz, .out
    inc l
    ld a, WARIO_ARM_ATTR
    ld [de], a
    xor a
    ret

.corner:
    dec e
    ld a, CORNER_COPY
    ld [de], a
    inc e
    inc l
    ld a, CORNER_ATTR
    ld [de], a
    xor a
    ret

.out:
    inc l
    or 1
    ret

; (.no_lid) A tile of the hammer's (C) over the board's top row, where a copy may go in: on both sides the right half's
; without its empty lines, which would take places the desk needs, and beside Wario the ones without what he hides. Z
HammerSide:
    push hl
    ld h, d
    ld l, e
    dec l
    dec l
    ld b, [hl]
    dec l
    ld a, [hl]
    cp 40 + 16
    jr nc, .whole
    ldh a, [hWalk]
    bit 2, a
    jr nz, .right
    ld a, b
    cp HAMMER_X + 6
    jr z, .first                ; (it hits, all of it in front of him)
    cp HAMMER_X
    jr z, .behind
    cp HAMMER_X + 8
    jr nz, .right
.behind:
    ld a, c
    add a
    add LOW(HammerBehind - 2 * (QUICK_TILE + $58))
    ld c, a
    ld b, HIGH(HammerBehind)
    bit 1, a
    jr nz, .copy
    ld a, l
    ld [wHammerAt], a
.copy:
    inc c
    ld a, [bc]                  ; (how far down)
    add [hl]
    ld [hl+], a
    inc l
    dec c
    ld a, [bc]
    jr .moved

.right:
    ld a, c
    cp QUICK_TILE + HAMMER_TILE
    jr nz, .whole
    ld a, [hl]
    cp HAMMER_TOP
    jr nz, .whole
    add HAMMER_DOWN
    ld [hl+], a
    inc l
    ld a, HAMMER_LOW
.moved:
    ld [hl], a
    ld a, LANE_ATTR | $08
    jr .in
.first:
    ld a, l
    ld [wHammerAt], a
.whole:
    ld a, LANE_ATTR
.in:
    pop hl
    inc l
    ld [de], a
    ld b, HIGH(wSprQuick)
    xor a
    ret

; (.eyes) The hammer's sprite at [wHammerAt] trades places with Wario's under it, which came first
HammerFirst:
    ld hl, wHammerAt
    ld a, [hl]
    and a
    jp z, QuickLower
    ld [hl], 0
    push de
    ld c, a
    ld h, d
    ld l, 0

.find:
    ld a, [hl+]
    cp 32 + 16
    jr nz, .next
    ld a, [hl]
    cp 120 + 8
    jr z, .found
.next:
    ld a, l
    add 3
    ld l, a
    cp c
    jr c, .find
    jr .done

.found:
    dec l
    ld e, c
    ld b, 4
.trade:
    ld a, [de]
    ld c, [hl]
    ld [hl+], a
    ld a, c
    ld [de], a
    inc e
    dec b
    jr nz, .trade
.done:
    pop de
    jp QuickLower

; (.no_lid) The lady's six sprites come one after the other, and in their place go the pose's own, which the third
; one's tile tells: $45, $49 with the tablet (a line lower), $37 with her arms folded
LadyList:
    dec e
    dec e
    dec e
    push bc
    push hl                     ; (her first sprite's attribute)
    ld a, l
    add 7
    ld l, a
    ld a, [hl]
    ld bc, LADY_TOP << 8 | 1
    ld hl, LadyPlaces
    bit 3, a
    jr z, .no_tablet
    inc c
    inc b
    ld l, LOW(LadyPlaces + 12)
.no_tablet:
    bit 1, a
    jr z, .pose
    ld c, 3
    ld l, LOW(LadyPlaces + 24)
.pose:
    push hl
    call LadyPage
    ld [hl], c
    pop hl
    ld c, LADY_TILE

.sprite:
    ld a, b
    ld [de], a
    inc e
    ld a, [hl+]
    ld [de], a
    inc e
    ld a, c
    ld [de], a
    inc e
    ld a, [hl+]
    ld [de], a
    inc e
    inc c
    bit 0, c
    jr nz, .sprite
    ld a, b
    add 8
    ld b, a
    cp LADY_TOP + 3 * 8
    jr c, .sprite
    dec e
    pop hl
    ld a, l
    add 5 * 4 + 1
    ld l, a
    pop bc
    xor a
    ret
    ASSERT LADY_TILE & 1 == 0 && HIGH(LadyPlaces) == HIGH(LadyPlaces + 24)
    ASSERT @ <= $7C00


; The game copies a lane's tiles one by one (HL = the tile's place in bank A, B = its number from 1 on): bank $19 has
; the two without a digit. The next tile up is the one nearer the board. Every puzzle comes here, so its way to VRAM is
; shorter than the original's: that pays for the check
DEF LANE_COVER EQU LANE_ATTR & ~$10 ; an empty tile next to a digit: the same colors (that bit does nothing on a GBC)

SECTION "lane tile", ROMX[$656B], BANK[6]
LaneTile:
    ld c, a
    ld a, b
    dec a
    swap a
    ld e, a
    ld a, [$CDCD]
    rra
    jr nc, .row
    ld a, $60                   ; a column's
    add e
    ld e, a
.row:
    ld d, $87
    ldh a, [hWalk]
    bit 5, a
    ld a, c
    call nz, LaneMark
    ld bc, $0010
    call $2925
    pop bc
    pop hl
    ret
    ASSERT @ <= $6597

; The "Give up?" box borrows the column's farthest tile for its arrow, and puts the empty one back afterwards
SECTION "arrow tile hook", ROMX[$6F70], BANK[6]
    call ArrowTile

SECTION "arrow tile back hook", ROMX[$6F7F], BANK[6]
    call EmptyTile

SECTION "lane marks", ROMX[$7F68], BANK[6]
ArrowTile:
    push af
    xor a                       ; (not the empty tiles' bank)
    call LaneMark
    pop af
    jp $2925
EmptyTile:
    call LaneMark
    jp $2925

; DE = a lane's tile, A = the bank it comes from: whether the lists need it
LaneMark:
    push af
    push hl
    ld h, a
    ldh a, [hWalk]
    bit 5, a
    jr z, .done                 ; (the others use that work RAM)
    ld a, e
    swap a
    add QUICK_TILE + $70
    ld l, a
    ld a, h
    ld h, HIGH(wSprQuick)
    cp $19
    jr z, .blank
    ld [hl], LANE_ATTR
    dec l
    ld a, [hl]
    and a
    jr nz, .done
    ld [hl], LANE_COVER
    jr .done

.blank:
    inc l
    ld a, [hl-]
    cp LANE_ATTR
    ld [hl], LANE_COVER
    jr z, .cover
    ld [hl], 0
.cover:
    dec l
    ld a, [hl]
    cp LANE_COVER
    jr nz, .done
    ld [hl], 0
.done:
    pop hl
    pop af
    ret


; (QuickSprites) The lady at Mario's desk and Wario at his are half map, half sprites: a new pose's tiles go in in
; the VBlank that takes its list
SECTION "lady pose", ROMX[$7C34], BANK[DX_LADY_BANK]
LadyPose::
    ldh a, [OamDma + 1]
    and 1
    add LOW(wLadyPose)
    ld l, a
    ld h, HIGH(wLadyPose)
    ld a, [hl]
    ld l, LOW(wLadyShown)
    cp [hl]
    jr z, .same
    ld c, a
    ldh a, [rLY]
    sub 144
    cp 8
    ret nc                      ; (too late: the next VBlank)
    ld [hl], c
    ld b, 0
    ld hl, LadySources
    ldh a, [hWalk]
    bit 2, a
    jr nz, .source
    ld l, LOW(WarioSources)
.source:
    add hl, bc
    add hl, bc
    ld a, [hl+]
    ldh [rHDMA1], a
    ld a, [hl]
    ldh [rHDMA2], a
    ld a, HIGH($8000 + (LADY_TILE + 2) * 16)
    ldh [rHDMA3], a
    ld a, LOW((LADY_TILE + 2) * 16)
    ldh [rHDMA4], a
    ld a, 1
    ldh [rVBK], a
    ld a, 10 - 1
    ldh [rHDMA5], a
    xor a
    ldh [rVBK], a

.same:
    ldh a, [hOamDirty]
    and $7F                     ; (LadyAsk)
    ldh [hOamDirty], a
    ret

LadySources:                    ; (big-endian, as HDMA1-2 take it)
    db HIGH(LADY_NONE), LOW(LADY_NONE)
    db HIGH(LadyTiles0 + 32), LOW(LadyTiles0 + 32)
    db HIGH(LadyTiles1), LOW(LadyTiles1)
    db HIGH(LadyTiles2), LOW(LadyTiles2)
WarioSources:
FOR I, WARIO_POSES
    db HIGH(WarioPose{d:I}), LOW(WarioPose{d:I})
ENDR
    ASSERT HIGH(WarioSources) == HIGH(LadySources)
    ASSERT @ <= $7D60


; (The screen's setup) The lady's six map cells or Wario's eight, whose tiles change with the pose: two at a time
SECTION "lady cells", ROMX[$7FAD], BANK[DX_LADYCELL_BANK]
LadyCells::
    ld de, .lady
    ld a, [wDxTheme]
    cp 20
    jr nz, .pair
    ld de, .wario
.pair:
    ld a, [de]
    inc de
    and a
    ret z
    ld l, a
    ld h, $98
    ldh a, [rLCDC]
    add a
    jr nc, .now

.hblank:
    ldh a, [rSTAT]
    and 3
    jr z, .hblank
.drawing:
    ldh a, [rSTAT]
    and 3
    jr nz, .drawing
.now:
    ld a, [de]
    ld [hl+], a
    inc a
    ld [hl], a
    inc de
    jr .pair

.lady:
FOR I, 3
    db LOW($9800 + (2 + I) * 32 + 17), LADY_TILE + 6 + 2 * I
ENDR
    db 0
.wario:
    db LOW(WARIO_CELLS + 2), LADY_TILE, LOW(WARIO_CELLS), LADY_TILE + 2
    db LOW(WARIO_CELLS + 32), LADY_TILE + 4, LOW(WARIO_CELLS + 34), LADY_TILE + 6, 0
    ASSERT HIGH(WARIO_CELLS + 34) == $98
    ASSERT @ <= $8000


; The line interrupt's own parts, for WRAM (QuickSetup)
SECTION "late stat image", ROMX[$5634], BANK[DX_LATE_BANK]
LateSetup:
    ld hl, LateStatImage
    ld de, LateStat
    ld b, (LateStatEnd - LateStat) / 4
.copy:
REPT 4
    ld a, [hl+]
    ld [de], a
    inc de
ENDR
    dec b
    jr nz, .copy
    ret

LateStatImage:
LOAD "late stat", WRAM0[$CA3A]
; The end of the line interrupt while slots are lent (StatTail; AF is on the stack). It comes right after VBlank, where
; it asks for one more; from there on, a slot gets its own sprite in each HBlank, the last at line 44. Line 47's is the
; game's.
LateStat::
    ldh a, [rLY]
    cp 47
    jr z, .leave
    push bc
    push de
    push hl
.saved:
    ld a, [LadyChange3.next + 1]
    cp 47
    jr nz, .line
    ldh a, [rLY]
    cp 144
    jr nc, .shown
    cp 46
    jr nc, .done
.shown:
    ld hl, wQuickTaken
    ld a, [hl]
    ld [hl], 0
    dec l
    and a
    jr nz, .taken
    ldh a, [OamDma + 1]
    ld [hl], a
.taken:
    ld a, [hl]
    and 1
    add LOW(wLateCount)
    ld l, a
    ld a, 45
    sub [hl]
    cp 45
    jr z, .none
    ld b, a
    ldh a, [rLY]
    cp 144
    jr nc, .ask
    cp b
    jr nc, .back
.ask:
    ld a, b                     ; (33 at the least, below the lady's)
    ASSERT LADY_LAST < 45 - MAX_LATE
    ld [LadyChange3.next + 1], a
    ld hl, wLadyAt
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ld a, [hl]
    inc a
    jr nz, .done                ; (the lady's lines come first)
    ld a, b
    ldh [rLYC], a
.done:
    pop hl
    pop de
    pop bc

.leave:
    ; the game may be about to write to VRAM, so it gets a whole HBlank (in VBlank it can at once)
    ldh a, [rSTAT]
    and 3
    jr z, .leave
    dec a
    jp z, VblTail.looked
    jp VblTail.portrait

.none:
    ldh a, [hWalk]
    res 6, a
    ldh [hWalk], a
    jr .done

.line:
    ldh a, [rLCDC]
    add a
    jr nc, .done
    ldh a, [rLY]
    cp 47
    jr nc, .done
.back:
    ld a, [wQuickShown]
    ld d, a
    and 1
    add LOW(wLateAt)
    ld l, a
    ld h, HIGH(wLateAt)
    ld e, [hl]
    inc l
    inc l
    ld a, [hl]
    ld [wLateLeft], a
    ld [wLateSp], sp
    ld h, d
    ld l, LOW_FIRST
    ld sp, hl
    ld h, HIGH($FE00)
    ld l, e

.slot:
    pop de
    pop bc
.drawing:
    ldh a, [rSTAT]
    and 3
    jr z, .drawing
.hblank:
    ldh a, [rSTAT]
    and 3
    jr nz, .hblank
    ld [hl], e
    inc l
    ld [hl], d
    inc l
    ld [hl], c
    inc l
    ld [hl], b
    inc l
    ld a, [wLateLeft]
    dec a
    ld [wLateLeft], a
    jr nz, .slot
    ld hl, wLateSp
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ld sp, hl
    ld a, 47
    ldh [rLYC], a
    ld hl, wStatCount           ; (LineStat counted this one, and it isn't the game's)
    dec [hl]
    jp LatePay

; Quick Picross's line interrupt (AF is on the stack). Only the lady has BG 3 and OBJ 1, so three times on her lines
; they get other colors, in the HBlank after a line that shows none of the old ones. The game may be in the middle of
; its tick, so each is as short as it can be, and line 47 and VBlank give back the time they take
LineStat::
    push hl
    ld hl, wLadyAt
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ldh a, [rLY]
    cp 47
    jr z, .split
    cp [hl]
    jr nz, .other

.change:
    inc hl
    jp hl

.other:
    ldh a, [rLYC]
    cp [hl]
    jr z, .change               ; (it came late)
    cp 47
    jr nz, .lent
    ldh a, [rLY]
    sub 47
    cp 144 - 47
    jr nc, .vblank

.game:
    pop hl
    push bc
    push de
    push hl
    jp StatGame

.lent:
    ; LateStat's line: straight there, so that it's done by line 47
    ld hl, wStatCount
    inc [hl]
    pop hl
.lent_popped:
    push bc
    push de
    push hl
    jp LateStat.saved

.split:
    ld a, h
    cp HIGH(LadyLines)
    jp z, LadySplit
    pop hl
    push bc
    push de
    push hl
    ld hl, $03E4                ; straight to the game's handler
    push hl
    ld a, 47
    jp $0A76
.vblank:
    ; VBlank's extra one, which waits for line 0 before the music starts
    ld a, 47
    ld [LadyChange3.next + 1], a
    ld a, [wDxStep]
    swap a
    ld hl, wLadyShown
    or [hl]
    ld hl, wLadyKey
    cp [hl]
    jr nz, .paint

.painted:
    ld a, [wLadyAt + 1]
    cp HIGH(LadyLines)
    jr nz, .game
    ldh a, [rLY]
    cp LADY_TOP - 16
    jr c, .top
    cp 144
    jr c, .late
.top:
    call LadyTop

.set:
    ld hl, sp + 4               ; the music's start, and below it where VBlank came from
    ld a, [hl+]
    cp LOW($04F3)
    jr nz, .game
    ld a, [hl+]
    cp HIGH($04F3)
    jr nz, .game
    jp LadyVblank

.paint:
    ld hl, LadyPaint
    call .far
    jr .painted
.late:                          ; on her lines already: the changes whose line has come
    ld hl, LadyCatch
    call .far
    jr .set

.far:                           ; (HL in that bank, with A)
    push af
    ld a, DX_LINES_BANK
    ld [rROMB], a
    pop af
    call StatHandler.jump
    ld a, [wCurBank]
    ld [rROMB], a
    ret

wLadyAt:     dw LadyOff         ; where her next change is: its line, then its code
LadyOff:     db $FF
wLadyKey:    db $FF             ; the fade step and pose the colors are for ($FF: none)
    ds (LateStat - @) & 3, 0
LateStatEnd:
ENDL
    ASSERT @ <= $5800

MACRO WRITE_COLORS
REPT \1
    ld [hl], 0
ENDR
ENDM
SECTION "lady lines image", ROMX[$6634], BANK[DX_LINES_BANK]
LadySetup:
    ld hl, LadyLinesImage
    ld de, LadyLines
    ld b, (LadyLinesEnd - LadyLines) / 4

.copy:
REPT 4
    ld a, [hl+]
    ld [de], a
    inc e
ENDR
    dec b
    jr nz, .copy
    ret

; The changes: the line each comes after, then its code. LadyPaint puts the lines and colors in
LadyLinesImage:
LOAD "lady lines", WRAMX[$D000], BANK[1]
LadyLines:
LadyChange1:
    db 0
    ld a, rOCPS_LADY
    ldh [rOCPS], a
    ld a, LOW(LadyChange2)
    ld [wLadyAt], a
.next:
    ld a, 0
    ldh [rLYC], a
    ld hl, rSTAT

.wait:
    bit 1, [hl]
    jr nz, .wait
    ld l, LOW(rOCPD)
.colors:
    WRITE_COLORS 4
    pop hl
    pop af
    reti

LadyChange2:
    db 0
    ld a, rOCPS_LADY
    ldh [rOCPS], a
    ld a, LOW(LadyChange3)
    ld [wLadyAt], a
.next:
    ld a, 0
    ldh [rLYC], a
    ld hl, rSTAT

.wait:
    bit 1, [hl]
    jr nz, .wait
    ld l, LOW(rOCPD)
.colors:
    WRITE_COLORS 4
    pop hl
    pop af
    reti

LadyChange3:
    db 0
    ld a, rOCPS_LADY
    ldh [rOCPS], a
    ld a, LOW(LadyDone)
    ld [wLadyAt], a
.next:
    ld a, 47                    ; (the line LateStat waits for, 47: none)
    ldh [rLYC], a
    ld hl, rSTAT

.wait:
    bit 1, [hl]
    jr nz, .wait
    ld l, LOW(rOCPD)
.colors:
    WRITE_COLORS 4
    ld l, LOW(rBCPD)
.low:
    WRITE_COLORS 2
    pop hl
    pop af
    reti

LadyDone:
    db $FF

; Line 47: the game's handler, without its look at the title and the wait for the next HBlank
LadySplit:
    ldh a, [rLCDC]
    bit 4, a
    jp z, LineStat.game
    ld hl, wStatCount
    inc [hl]
    ld l, LOW(wShadowLcdc)
    res 4, [hl]
    ld hl, sp + 4               ; carry: in the game's delay loop, where her changes come off its count
    ld a, [hl+]
    sub $0D
    cp $08
    jr nc, .place
    ld a, [hl]
    sub $07
    cp 1
.place:
    ld hl, rSTAT                ; (nothing from here on changes the carry)

.wait:
    bit 1, [hl]
    jr nz, .wait
    ld a, [wShadowLcdc]
    ldh [rLCDC], a
    pop hl
    jr c, .pay
    pop af
    reti

.pay:
    push bc
    push de
    push hl
    ld c, LADY_ROUNDS
    jp LatePay.rounds

; VBlank's extra line interrupt is over now while the game is in the middle of its tick, with what its handler does. In
; the delay loop it waits as ever
LadyVblank:
    ld hl, sp + 16
    ld a, [hl+]
    sub $0D
    cp $08
    jr nc, .busy
    ld a, [hl]
    cp $07
    jp z, LineStat.game
.busy:
    ld hl, wShadowLcdc
    set 4, [hl]
    ld l, LOW(wStatCount)
    inc [hl]
    pop hl
    ldh a, [hWalk]
    bit 6, a
    jp nz, LineStat.lent_popped
    pop af
    reti

; Her top colors, and the first change's line for LYC. Carry: it may be past VBlank
LadyTop:
    ld a, LOW(LadyChange1)
    ld [wLadyAt], a
.line:
    ld a, 0
    ldh [rLYC], a
    ld a, rOCPS_LADY
    ldh [rOCPS], a
    ld a, rBCPS_LADY
    ldh [rBCPS], a
    ld hl, rSTAT
    jr nc, .in_vblank

.wait:
    bit 1, [hl]
    jr nz, .wait
.in_vblank:
    ld l, LOW(rOCPD)
.colors:
    WRITE_COLORS 4
    jr nc, .last
    ld l, LOW(rSTAT)            ; (the end of an HBlank leaves time for 20 cycles, not for all eight)

.wait_again:
    bit 1, [hl]
    jr nz, .wait_again
    ld l, LOW(rOCPD)
.last:
    WRITE_COLORS 2
    ld l, LOW(rBCPD)
.low:
    WRITE_COLORS 2
    dec l
    ld [hl], rBCPS_LADY         ; (for the last change)
    ret
    ds (LadyLines - @) & 3, 0
LadyLinesEnd:
ENDL
    ASSERT LateStatEnd <= wHammerAt && LadyLinesEnd <= wQuickB
    ASSERT LadyChange1.colors - LadyChange1 == LadyChange2.colors - LadyChange2

; The changes whose line has come or is near (this interrupt may last three more), and the line after those for LYC
LadyCatch:
    push bc
    push de
    ld de, LadyChange2 - LadyChange1
    ld a, [wLadyAt]
    cp LOW(LadyDone)
    jr nz, .from
    ld a, LOW(LadyChange1)
.from:
    ld l, a
    ld h, HIGH(LadyLines)

.change:
    ld a, l
    ld [wLadyAt], a
    ld a, [hl]
    ldh [rLYC], a
    ldh a, [rLY]
    add 3
    cp [hl]
    jr c, .done

.line:
    ldh a, [rLY]
    cp [hl]
    jr c, .line
    ld a, rBCPS_LADY
    ldh [rBCPS], a
    push hl
    inc l
    inc l
    ld a, [hl-]                 ; (its own way to say where)
    ldh [rOCPS], a
    dec l
    ld a, l
    cp LOW(LadyChange3)
    ld a, LadyChange1.colors + 1 - LadyChange1
    jr nz, .place
    ld a, LadyChange3.colors + 1 - LadyChange3
.place:
    add l
    ld l, a
    ld c, LOW(rOCPD)

.wait:
    ldh a, [rSTAT]
    and 3
    jr nz, .wait
REPT 4
    ld a, [hl+]
    inc l
    ldh [c], a
ENDR
    ld a, l
    cp LOW(LadyChange3.colors + 1 + 8)
    jr z, .last
    pop hl
    add hl, de
    jr .change

.last:
    inc l
    inc l
    ld c, LOW(rBCPD)
REPT 2
    ld a, [hl+]
    inc l
    ldh [c], a
ENDR
    pop hl
    ld a, LOW(LadyDone)
    ld [wLadyAt], a
    ld a, 47
    ldh [rLYC], a
.done:
    ldh a, [rIF]                ; (one already done may have asked for its interrupt meanwhile)
    and ~2
    ldh [rIF], a
    pop de
    pop bc
    ret

; QuickOam in VBlank, while the game is in the middle of its tick. It takes until about line 24 and VBlank's end up to
; seven more lines, so her top colors go in before it, and the line interrupt may come meanwhile
QuickVblank::
    ld a, [wLadyAt + 1]
    cp HIGH(LadyLines)
    jr nz, .list
    ldh a, [rLY]
    cp 144
    call LadyTop
    ldh a, [rIE]
    push af
    ld a, 2
    ldh [rIE], a
    ldh a, [rIF]
    and ~2
    ldh [rIF], a
    ei
    call .list

.wait:
    ld hl, wLadyAt              ; (a change due before VBlank's end still comes here)
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ldh a, [rLY]
    cp 47
    jr nc, .on
    add 7
    cp [hl]
    jr nc, .wait
.on:
    di
    pop af
    ldh [rIE], a
    ret

.list:
    ld b, DX_QUICK_BANK
    ld de, QuickOam
    jp FarCall

    ASSERT @ <= $6800


SECTION "lady colors", ROMX[$6234], BANK[DX_LINES_BANK]
; [wLadyKey] has another pose or fade step: its colors and lines into the code (A = the new key, HL = LadyPaint)
LadyPaint:
    push bc
    push de
    ld [wLadyKey], a
    ld b, a
    ldh a, [hWalk]
    bit 2, a
    jr z, .none                 ; (Wario's poses need none)
    ld a, b
    and $0F
    jr z, .none
    ld c, a                     ; step * 3 + pose
    ld a, b
    swap a
    and $0F
    cp 3
    jr z, .none                 ; (white: no list)
    jr c, .step
    dec a
.step:
    ld b, a
    add a
    add b
    add c
    ld hl, LadyLists - LADY_STEP
    ld de, LADY_STEP

.find:
    add hl, de
    dec a
    jr nz, .find
    ld a, [hl+]
    ld [LadyChange1], a
    ld [LadyTop.line + 1], a
    ld de, LadyChange1.colors + 1
    call .four
    ld a, [hl+]
    ld [LadyChange2], a
    ld [LadyChange1.next + 1], a
    ld de, LadyChange2.colors + 1
    call .four
    ld a, [hl+]
    ld [LadyChange3], a
    ld [LadyChange2.next + 1], a
    ld de, LadyChange3.colors + 1
    call .four
    ld e, LOW(LadyChange3.low + 1)
    call .two
    ld de, LadyTop.colors + 1
    call .four
    ld e, LOW(LadyTop.last + 1)
    call .two
    ld e, LOW(LadyTop.low + 1)
    call .two
    ld a, [hl]
    ld [LadyChange2 + 2], a
    ld a, LOW(LadyDone)
    ld b, HIGH(LadyDone)
    jr .place

.none:
    ld a, LOW(LadyOff)
    ld b, HIGH(LadyOff)
.place:
    ld [wLadyAt], a
    ld a, b
    ld [wLadyAt + 1], a
    pop de
    pop bc
    ret

.four:
    call .two
.two:
REPT 2
    ld a, [hl+]
    ld [de], a
    inc e
    inc e
ENDR
    ret

INCLUDE "lady_lists.inc"
    ASSERT @ <= $6400


SECTION "quick setup", ROMX[$7D00], BANK[DX_QUICKSET_BANK]

; WalkSetup: LatePay into WRAM, where the line interrupt finds it whatever ROM bank is in, the
; player's palettes, and two empty lists
QuickSetup::
    ld hl, LatePayImage
    ld de, LatePay
    ld b, LatePayEnd - LatePay
    call .copy
    ld de, wWarioSprites
    ld b, 4 * WARIO_SPRITES
    call .copy                  ; (after the image)
    ld a, [wDxTheme]
    cp 20
    jr z, .wario                ; (his palettes are next)
    ld hl, SprQuickM
.wario:
    ld de, wSprQuick + DESK_LAYERS
    ld b, SPR_QUICK_SIZE
    call .copy
    ld hl, wQuickA
    call .hide
    ld hl, wQuickB
    call .hide
    ld hl, wLateAt
    ld b, wLadyShown + 1 - wLateAt
    call .zero
    ld [wHammerAt], a
    ld a, HIGH(wQuickA)
    ld [wQuickShown], a
    ldh [OamDma + 1], a
    ld b, DX_LATE_BANK
    ld de, LateSetup
    call FarCall
    ld b, DX_LINES_BANK
    ld de, LadySetup
    jp FarCall

.hide:
    ld b, $A0
.zero:
    xor a
.byte:
    ld [hl+], a
    dec b
    jr nz, .byte
    ret

.copy:
    ld a, [hl+]
    ld [de], a
    inc e
    dec b
    jr nz, .copy
    ret

LatePayImage:
LOAD "late pay", WRAM0[$CD00]
; In the game's delay loop: its count less the time this took (11.5 rounds a line)
LatePay:
    ld hl, sp + 8
    ld a, [hl+]
    sub $0D
    cp $08
    jr nc, .paid
    ld a, [hl]
    cp $07
    jr nz, .paid
    ld a, [wQuickShown]
    and 1
    add LOW(wLateCount)
    ld l, a
    ld h, HIGH(wLateCount)
    ld b, [hl]
    ld a, b
    add a
    add a
    add a
    add b
    add b
    add b
    srl b
    add b
    add 21
    ld c, a

.rounds:
    ld hl, sp + 2
    ld a, [hl]
    sub c
    ld e, a
    inc hl
    ld a, [hl]
    sbc 0
    ld d, a
    jr c, .short
    or e
    jr nz, .count
.short:
    ; (one round stays, and the next ones pay the rest)
    ld a, 1
    sub e
    ld e, a
    ldh a, [hDebt]
    add e
    ldh [hDebt], a
    jr nc, .owed
    ldh a, [hDebt + 1]
    inc a
    ldh [hDebt + 1], a
.owed:
    ld de, 1

.count:
    ld [hl], d
    dec hl
    ld [hl], e
.paid:
    jp LateStat.done

LatePayEnd:
ENDL
    ASSERT LatePayEnd <= wLateAt
; the sprites over Wario's portrait, right after the images, then both players' palettes, his first
INCLUDE "quick_data.inc"
    ASSERT @ <= $8000
