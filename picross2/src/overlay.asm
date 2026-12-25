; Picross 2 DX (EN) - the portrait's overlay sprites (design/portrait.py overlay_plan): where a
; cell's picture needs a second main color, a sprite over the cell draws those pixels, looked up
; by the tile's hash (hHash) or a zoned picture's own list.

INCLUDE "common.inc"
INCLUDE "banks.inc"

; The cache's slots from .slot on (E = LOW(wOvlCache)): one that isn't marked is done, a marked one gets its sprite
MACRO OVL_SLOT_MARKED
    ld h, HIGH(wOvlCache)
    ld l, e
    bit 7, [hl]
    jr z, .next
ENDM

MACRO OVL_SLOT_LOOKUP
    push de
    ld a, e
    add LOW(FIRST_OVL_SLOT - $80 - LOW(wOvlCache))
    call OvlFind
    pop de
    and a
    jr z, .none
    sub OVL_TILE - 1
.none:
    ld h, HIGH(wOvlCache)
    ld l, e
    res 7, [hl]
    cp [hl]
    jr z, .next
    ld [hl], a
    ld hl, wOvlDirty
    set 1, [hl]
.next:
    inc e
    ld a, e
    cp LOW(wOvlCache) + LAST_OVL_SLOT - FIRST_OVL_SLOT + 1
    jr nz, .slot
ENDM

; $7D68 is the end mark ($FF) of the game's last sprite list (247, Mario's blink on STAGE CLEAR!!)
SECTION "overlay code", ROMX[$7D69], BANK[DX_OVL_BANK]

; Idle time: the marked slots looked up while the frame has room, then the list built
OvlRefresh::
    ld hl, wOvlDirty
    bit 0, [hl]
    jr z, .list
    ld e, LOW(wOvlCache)
.slot:
    OVL_SLOT_MARKED
    call OvlLinesLeft
    cp 20                       ; (the list's building and putting in after)
    ret c
    OVL_SLOT_LOOKUP
    ld hl, wOvlDirty
    res 0, [hl]

    ; a picture waiting for its DMA, its tiles' hashes in: the cache now answers to it
    ldh a, [hPicLen]
    and a
    jr z, .list
    ldh a, [hHashPending]
    and a
    jr nz, .list
    ldh a, [hPicSrc]
    ld [wOvlPicSrc], a
    ldh a, [hPicSrc + 1]
    ld [wOvlPicSrc + 1], a
.list:
    bit 1, [hl]
    jr z, .emit
    call OvlLinesLeft
    cp 12
    ret c
    ld hl, wOvlDirty
    res 1, [hl]
    ld b, DX_OVLE_BANK
    ld de, OvlBuild
    call FarCall
.emit:
    ; the built list into the shadow OAM, or VBlank's ColorOAM puts it in
    ld a, [wOvlDirty]
    and a
    ret nz
    ld a, [wOvlReady]
    and a
    jr z, .put

    ; in again here once the game's tail clear has wiped it, so VBlank stays as short as the
    ; original's
    ld a, [wOamKeep]
    and a
    ret z
    xor $A0
    add 3
    ld l, a
    ld h, HIGH($C000)
    bit 3, [hl]
    ret nz
.put:
    call OvlLinesLeft
    cp 9
    jr c, .in_vblank
    ld b, DX_OVLE_BANK
    ld de, OvlEmit
    ldh a, [hWalk]
    bit 5, a
    jp nz, FarCall

    ; with many sprites it takes longer than that, and a VBlank in the middle has to put them all in, not show half
    ldh a, [hOamDirty]
    push af
    ld a, 1
    ldh [hOamDirty], a
    call FarCall
    pop af
    ldh [hOamDirty], a
    ret

.in_vblank:
    ld a, 1
    ldh [hOamDirty], a
    ret

; A = whole lines until VBlank (0 once it has come since the game's wait began); in the game's
; delay loop, until the next interrupt (as PortLinesLeft); all the time there is with the LCD off
OvlLinesLeft:
    ldh a, [rLCDC]
    add a
    ld a, $FF
    ret nc                      ; (the screen's setup, LCD off)
    ldh a, [hDelayMode]
    and a
    jr nz, .delay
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

.delay:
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
    add 145
    jr .lyc

.dvbl:
    cpl
    add 43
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
    jr z, .lines
    jr nc, .ahead
    add 154
.ahead:
    cp h
    jr nc, .lines
    ld h, a
.lines:
    ld a, h
    ret

; A = a portrait tile ($84-$9F, less $80): A = its sprite's tile, 0 for none
OvlFind:
    ld b, a

    ; the scan's hash of the tile's content, and the slot's records (sum, rotate-xor, tile)
    ld a, b
    add a
    add LOW(hHash)
    ld c, a
    ldh a, [c]
    ld d, a
    inc c
    ldh a, [c]
    ld e, a
    ld a, b
    sub FIRST_OVL_SLOT - $80
    add LOW(OvlIndex)
    ld l, a
    ld a, 0
    adc HIGH(OvlIndex)
    ld h, a
    ld a, [hl]
    add LOW(OvlRecords)
    ld l, a
    ld a, 0
    adc HIGH(OvlRecords)
    ld h, a
    ld a, [hl+]
    and a
    ret z
    ld c, a

.rec:
    ld a, [hl+]
    cp d
    jr nz, .skip2
    ld a, [hl+]
    cp e
    jr nz, .skip1
    ld a, [hl]
    ret

.skip2:
    inc hl
.skip1:
    inc hl
    dec c
    jr nz, .rec
    xor a
    ret

; (OvlWaiting) The marked slots looked up in VBlank, until line 0
OvlSlots::
    ld e, LOW(wOvlCache)
.slot:
    OVL_SLOT_MARKED
    ldh a, [rLY]
    cp 144
    ret c
    OVL_SLOT_LOOKUP
    ld hl, wOvlDirty
    res 0, [hl]
    ldh a, [hPicSrc]
    ld [wOvlPicSrc], a
    ldh a, [hPicSrc + 1]
    ld [wOvlPicSrc + 1], a
    ret

INCLUDE "overlay_tables.inc"
    ASSERT @ <= $8000


SECTION "overlay waiting", ROMX[$7F90], BANK[DX_WAIT_BANK]

; (PictureWhenReady) A picture keeps waiting for its sprites. With the game busy no idle time comes (the pause box
; takes 15 frames), or too little of it, so the VBlanks do a part each: the game waits for line 0 in them anyway
OvlWaiting::
    ld a, [wOvlWait]
    cp OVL_PARTS
    ret c
    ldh a, [hDelayMode]
    and a
    ret nz
    ld hl, sp + 27              ; where the VBlank came from
    ld a, [hl]
    cp HIGH(SPRITE_CODE)
    ret z
    and a
    jr z, .no_work              ; (the game's wait for VBlank)
    ld a, [wVblankCame]
    and a
    ret z                       ; idle time is at it just now
.no_work:
    ldh a, [hWalk]
    cp 4
    jr z, .easy
    bit 5, a
    ret z
    ldh a, [hOamHeldLast]
    cp 2
    ret nc                      ; (this VBlank makes a whole list)
    jr .part

.easy:
    ld a, [wOamNext]
    ld hl, hOamSeen
    xor [hl]
    ld l, LOW(hOamDirty)
    or [hl]
    ret nz                      ; the game's sprites come first
    ld l, LOW(hOamHeld)
    inc [hl]                    ; (nothing new for the hardware)
.part:
    ldh a, [hHashPending]
    and a
    ld b, DX_PORTRAIT_BANK
    ld de, PictureHashes
    jr nz, .far
    ; (then a marked slot is the clock's: not here, or the list with his sprites would seem old)
    ld a, [wOvlPicSrc + 1]
    and a
    ld b, DX_OVL_BANK
    ld de, OvlSlots
    jr z, .far
    ld hl, wOvlDirty
    bit 1, [hl]
    res 1, [hl]
    ld b, DX_OVLE_BANK
    ld de, OvlBuild
    jr nz, .far

    ; Quick Picross's list; idle time makes the next one itself
    ld a, [wVblankCame]
    and a
    ret z
    ldh a, [hWalk]
    bit 5, a
    ld de, OvlEmit
    jr z, .far
    ld b, DX_LINES_BANK
    ld de, QuickVblank
.far:
    jp FarCall

    ASSERT @ <= $8000


SECTION "overlay pictures", ROMX[$7B80], BANK[DX_OVLP_BANK]

; (OvlMark) A picture with zones of its own (the scan holds its tiles) has a list of its sprites, one for every slot:
; into the cache, for the list to be built
OvlPicture::
    ldh a, [hPicHdr]
    ld c, a
    ldh a, [hPicHdr + 1]
    ld d, a
    ld hl, OvlPictures
    ld a, [hl+]
    ld e, a

.pic:
    ld a, [hl+]
    cp c
    jr nz, .next_pic
    ld a, [hl]
    cp d
    jr z, .found
.next_pic:
    inc hl
    inc hl
    inc hl
    dec e
    jr nz, .pic
    ret

.found:
    inc hl
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ld de, wOvlCache
.slot:
    ld a, [hl+]
    ld [de], a
    inc e
    ld a, e
    cp LOW(wOvlCache) + LAST_OVL_SLOT - FIRST_OVL_SLOT + 1
    jr nz, .slot
    ldh a, [hPicSrc]
    ld [wOvlPicSrc], a
    ldh a, [hPicSrc + 1]
    ld [wOvlPicSrc + 1], a
    xor a
    ld [wOvlReady], a
    ld a, 2
    ld [wOvlDirty], a
    ret

INCLUDE "overlay_pictures.inc"
    ASSERT @ <= $7C00


SECTION "overlay emit", ROMX[$7E40], BANK[DX_OVLE_BANK]

; The list into the shadow OAM (ColorOAM and idle time, on the portrait's screens). The game's sprites end at the first
; of two hidden slots past wOamNext, or at the first old overlay (the bank bit: on these screens only they have it)
OvlEmit::
    ldh a, [hWalk]
    bit 5, a
    jp nz, QuickEmit
    ld a, [wOamNext]
    ld l, a
    ld h, HIGH($C000)

.find:
    ld a, l
    cp $A0
    ret nc                      ; OAM full
    ld a, [hl]
    dec a
    cp $EF
    jr nc, .hidden
    inc l
    inc l
    inc l
    ld a, [hl]
    dec l
    dec l
    dec l
    bit 3, a
    jr nz, .found

.next:
    ld a, l
    add 4
    ld l, a
    jr .find

.hidden:
    ld a, l
    add 4
    cp $A0
    jr nc, .found
    ld e, a
    ld d, h
    ld a, [de]
    dec a
    cp $EF
    jr c, .next
.found:
OvlEmitAt::
    ; HL: where they go; as many as fit. A whole list still there or past it needs no copy (one not marked ready may be
    ; half there: this is a VBlank that came while idle time was at it)
    ld a, [wOvlReady]
    and a
    jr z, .place
    ld a, [wOamKeep]
    and a
    jr z, .place
    xor $A0
    cp l
    jr c, .place
    add 3
    ld e, a
    ld d, h
    ld a, [de]
    bit 3, a
    ret nz

.place:
    ; the last slots of the 40: the game's own list grows and shrinks without moving them, so a VBlank has
    ; nothing to copy, and no slot of theirs has another sprite's tile while the DMA is at it. Without room
    ; for both, right after the game's
    ld a, [wOvlCount]
    ld b, a
    add a
    add a
    cpl
    add $A0 + 1
    ld e, a
    cp l
    jr nc, .room
    ld a, $A0
    sub l
    rrca
    rrca
    ld b, a
    ld e, l
    xor a
    jr .keep

.room:
    ; (a screen's first list, with none of the game's: the first slots, as a fade's DMA goes in just before line 0)
    ld a, [wOvlBase]
    xor $A0
    or l
    jr nz, .last
    ld e, a
.last:
    ld a, e
    xor $A0
.keep:
    ld [wOamKeep], a

    ; the last list's, where it began further up, hidden
    ld a, [wOvlBase]
    cp l
    jr nc, .old
    ld a, l
.old:
    ld l, a
    cp e
    jr nc, .copy
    add 3
    ld l, a
    bit 3, [hl]
    jr z, .hidden_old
    sub 3
    ld l, a
    ld [hl], 0
    add 3
.hidden_old:
    inc a
    jr .old

.copy:
    ld l, e
    ld a, e
    ld [wOvlBase], a
    ld de, wOvlList
    inc b
    jr .count

.sprite:
REPT 4
    ld a, [de]
    ld [hl+], a
    inc e
ENDR
.count:
    dec b
    jr nz, .sprite
    ; what a waiting picture waits for (a slot to look up since, as the clock's every second, doesn't matter)
    ld a, [wOvlDirty]
    and 2
    ret nz
    inc a
    ld [wOvlReady], a
    ret

; The list of the cache's sprites, each over its cell: rows of 5, 5, 6, 6 and 6 tiles from map
; column 1 (OvlYX)
OvlBuild::
    xor a
    ld [wOvlReady], a
    ld [wOamKeep], a
    ld hl, wOvlList
    ld bc, OvlOrder
    ldh a, [hWalk]
    bit 5, a
    jr z, .build
    ld bc, OvlOrderQuick        ; three runs
    call .build
    ld [wOvlEyes], a
    inc bc
    call .build
    ld [wOvlFirst], a
    inc bc
.build:
    ld a, [bc]
    and a
    jr z, .built
    ld e, a
    ld d, HIGH(wOvlCache)
    ld a, [de]
    and $7F                     ; (one still to look up keeps its old sprite meanwhile)
    jr z, .skip
    push bc
    ld b, HIGH(OvlYX)
    ld c, e
    ld e, a
    ld a, [bc]
    ld [hl+], a
    ld a, c
    add 32
    ld c, a
    ld a, [bc]
    ld [hl+], a
    ld a, e
    add OVL_TILE - 1
    ld [hl+], a
    ld a, OVL_SPLIT
    cp e
    ld a, $0A
    adc 0                       ; OBJ 2's tiles first, then OBJ 3's (VRAM bank 1)
    ld [hl+], a
    pop bc
    ld a, l
    cp LOW(wOvlList) + 4 * MAX_OVL
    jr z, .built

.skip:
    inc bc
    jr .build

.built:
    ld a, l
    sub LOW(wOvlList)
    rrca
    rrca
    ld [wOvlCount], a
    ret

; (PortraitCheck) C = a recolored tile's hHash byte + 1: on the overlays' screens, its slot's
; sprite to look up
OvlMarkTile::
    ldh a, [hWalk]
    bit 2, a
    ret z
    ld a, c
    sub LOW(hHash) + 1 + 2 * (FIRST_OVL_SLOT - $80)
    ret c
    rra                         ; (no borrow: carry clear) halved
    add LOW(wOvlCache)
    ld l, a
    ld h, HIGH(wOvlCache)
    set 7, [hl]
    jr OvlMarked

; (PictureHashes) on the overlays' screens, the known picture's slots' sprites to look up
OvlMark::
    ldh a, [hWalk]
    bit 2, a
    ret z
    xor a
    ld [wPicReady], a
    ld [wOvlPicSrc + 1], a
    ld a, [wDxPortGeneric]
    cp 2
    ld b, DX_OVLP_BANK
    ld de, OvlPicture
    jp z, FarCall
    call OvlMarked
    ldh a, [hPicFirst]
    ld b, a
    ldh a, [hPicLast]
    ld c, a

.slot:
    ld a, b
    sub FIRST_OVL_SLOT - $80
    jr c, .next
    add LOW(wOvlCache)
    ld l, a
    ld h, HIGH(wOvlCache)
    set 7, [hl]
.next:
    ld a, b
    inc b
    cp c
    jr c, .slot
    ret

OvlMarked:
    ld hl, wOvlDirty
    set 0, [hl]
    ret

SECTION "overlay order", ROMX[$6FE0], BANK[DX_OVLE_BANK]

; The slots' cache entries, in the order their sprites go in the list: the eyes' row first, the
; mallet's last, so a full OAM (the game's hint numbers) drops the least
OvlOrder:
FOR I, 10, 22
    db LOW(wOvlCache) + I
ENDR
FOR I, 5, 10
    db LOW(wOvlCache) + I
ENDR
FOR I, 0, 5
    db LOW(wOvlCache) + I
ENDR
FOR I, 22, 28
    db LOW(wOvlCache) + I
ENDR
    db 0

    ASSERT @ <= $7000


SECTION "overlay positions", ROMX[$7F00 + LOW(wOvlCache)], BANK[DX_OVLE_BANK]

; Per slot from $84, at the same low byte as its cache entry: the sprite's Y, 32 bytes on its X
OvlYX:
FOR S, FIRST_OVL_SLOT, LAST_OVL_SLOT + 1
    DEF T = S - FIRST_OVL_SLOT
    IF T < 5
        db 16
    ELIF T < 10
        db 24
    ELIF T < 16
        db 32
    ELIF T < 22
        db 40
    ELSE
        db 48
    ENDC
ENDR
    ds 32 - (LAST_OVL_SLOT - FIRST_OVL_SLOT + 1)
FOR S, FIRST_OVL_SLOT, LAST_OVL_SLOT + 1
    DEF T = S - FIRST_OVL_SLOT
    IF T < 5
        db 16 + 8 * T
    ELIF T < 10
        db 16 + 8 * (T - 5)
    ELIF T < 16
        db 16 + 8 * (T - 10)
    ELIF T < 22
        db 16 + 8 * (T - 16)
    ELSE
        db 16 + 8 * (T - 22)
    ENDC
ENDR


SECTION "overlay start", ROMX[$76CC], BANK[DX_REST_BANK]

; (WalkSetup) The first picture's sprites: a slot holding the resting face's tile or How to Play's
; gets its sprite from the build's table; any other stays marked, to look up in idle time
OvlStart::
    ld hl, PortraitRestHash + 2     ; (the tables start at tile $83, the slots at $84)
    ld de, PortraitRestOvl
    call .set
    ld hl, PortraitHowtoHash + 2
    ld de, PortraitHowtoOvl
.set:
    ld bc, (LOW(wOvlCache) << 8) | (LOW(hHash) + 2 * (FIRST_OVL_SLOT - $80))

.slot:
    push hl
    ldh a, [c]
    cp [hl]
    jr nz, .next
    inc hl
    inc c
    ldh a, [c]
    dec c
    cp [hl]
    jr nz, .next
    ld h, HIGH(wOvlCache)
    ld l, b
    ld a, [de]
    ld [hl], a
.next:
    pop hl
    inc hl
    inc hl
    inc c
    inc c
    inc de
    inc b
    ld a, b
    cp LOW(wOvlCache) + LAST_OVL_SLOT - FIRST_OVL_SLOT + 1
    jr nz, .slot
    ret

    ASSERT @ <= $7700


SECTION "overlay split", ROMX[$7F88], BANK[DX_SPLIT_BANK]

; Easy's BGM list fills the sprite table (its first sprite is the red box's edge, $6D). The portrait lies above line 40
; and the list below 71, so each gets a set of sprites of its own (StatTail puts the second in)
OvlSplit::
    ldh a, [hWalk]
    cp 4
    ret nz                      ; (Quick Picross's own way is quick.asm)
    ld a, [$C002]
    cp $6D
    ret nz
    ld a, [wOamKeep]            ; (the whole of the portrait's list is in, or it's still being looked up)
    ld hl, wOvlDirty
    or [hl]
    ret nz
    ld a, [wOvlCount]
    and a
    ret z
    add a
    add a
    ld b, a

.line:
    ; past line 47, which still shows the last list
    ld a, [wVblankCame]
    and a
    ret nz
    ldh a, [rLY]
    cp 48
    jr c, .line
    cp 128
    ret nc
    ld hl, wOvlList
    ld de, wSplitTop

.top:
    ld a, [hl+]
    ld [de], a
    inc e
    dec b
    jr nz, .top
    ld a, $A0
    sub e
    ld b, a
    xor a

.hide:
    ld [de], a
    inc e
    dec b
    jr nz, .hide
    ld hl, $C000
    ld de, wSplitRest
    ld b, 40

.rest:
REPT 4
    ld a, [hl+]
    ld [de], a
    inc e
ENDR
    dec b
    jr nz, .rest
    ld a, $84
    ldh [hWalk], a
    ld a, HIGH(wSplitTop)
    ldh [OamDma + 1], a
    ret

    ASSERT @ <= $8000
