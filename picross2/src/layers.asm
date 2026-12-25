; Sprites in two layers (hWalk bit 0): Wario's walking screens take his tiles from VRAM bank 1, palettes OBJ 1-7
; (SprWalkW), and a tile with more colors than one palette holds gets a second sprite (tile + $84, OvlAttr) in the
; slots after the game's (on the maps, bit 3: right after its own sprite). Bit 1 adds background sprites (Anchors).

INCLUDE "common.inc"

SECTION "layer code", ROMX[$7C00], BANK[DX_LAYER_BANK]

ColorOAMLayers::
    ld hl, $C000
    ld a, [wDxSprHi]
    ld d, a
.loop:
    ld a, [hl]
    dec a
    cp $EF
    jr nc, .hidden
    inc l
    inc l
    ld e, [hl]                  ; tile
    inc l
    bit 7, e
    jr nz, .high

.game:
    ld a, [hl]
    and $F0
    ld c, a
    ld a, [de]
    bit 4, c
    jr z, .obp0
    or $04
.obp0:
    or c
    ld [hl+], a
    ld a, l
    cp $A0
    jr c, .loop
    ret                         ; all 40 slots are the game's: no room for second layers

.high:
    bit 3, [hl]
    jr z, .game
    dec l                       ; a second layer from before: the game's sprites end here
    dec l
    dec l
    jr .tail

.hidden:
    ; the game packs its sprites from slot 0: two hidden in a row end them
    ld a, l
    add 4
    cp $A0
    jr nc, .tail
    ld e, a
    push hl
    ld l, e
    ld a, [hl]
    pop hl
    dec a
    cp $EF
    jr nc, .tail
    ld l, e
    jr .loop

.tail:
    ld a, l
    add 2
    ldh [hWalkTail], a          ; the tile byte of the first slot after the game's sprites
    ld b, h
    ld c, l                     ; BC: where the second layers go
    ldh a, [hWalk]
    rra
    jr nc, .anchors

    ; on the maps (hWalk bit 3), with the game's build whole and the game waiting, each second layer
    ; goes right after its sprite, so a sprite keeps its place among the game's (the maps draw the
    ; figure twice); elsewhere the game may change its sprites in place, so they stay where they are
    ldh a, [hWalk]
    bit 3, a
    jr z, .append
    ld a, [wOamNext]
    and a
    jr nz, .append
    ld a, [wVblankCame]
    and a
    jr nz, .append
    call InterleaveLayers
    jr c, .append
    ldh a, [hWalkTail]
    ld c, a                     ; past the last second layer
    jr .anchors

.append:
    ldh a, [hWalk]
    bit 4, a
    jp nz, CredLayers
    ld d, HIGH(OvlAttr)
    ld l, 2                     ; the game's sprites' tiles
.layer:
    ldh a, [hWalkTail]
    cp l
    jr z, .anchors
    ldh a, [hOvlAdd]
    add [hl]
    ld e, a
    ld a, [de]
    and a
    jr nz, .add

.next:
    ld a, l
    add 4
    ld l, a
    jr .layer

.add:
    ld e, a                     ; the second layer's palette and bank
    ld a, c
    cp $A0
    ret nc                      ; OAM full
    dec l
    dec l
    ld a, [hl+]                 ; Y
    ld [bc], a
    inc c
    ld a, [hl+]                 ; X
    ld [bc], a
    inc c
    ld a, [hl+]                 ; tile
    add LAYER_TILE
    ld [bc], a
    inc c
    ld a, [hl]                  ; flips and priority from the game's sprite
    and $E0
    or e
    ld [bc], a
    inc c
    dec l
    jr .next

.anchors:
    ; sprites that belong to the background (the study room's globe, the figures' colors) move with the scroll
    ldh a, [hWalk]
    bit 1, a
    jr z, .hide_old
    ldh a, [hAnchors]
    ld l, a
    ldh a, [hAnchors + 1]
    ld h, a
    ld d, [hl]
    inc hl

.anchor:
    ld a, c
    cp $A0
    ret nc                      ; OAM full
    ld a, [wGameScx]
    ld e, a
    ld a, [hl+]                 ; map x + 8
    sub e
    jr c, .off
    cp 168
    jr nc, .off
    ld e, a

    ; and the game's SCY: the study room scrolls down too, and the globe has to go up with it
    ld a, [wGameScy]
    cpl
    inc a
    add [hl]                    ; y + 16 less SCY
    inc hl
    cp 160
    jr nc, .off_y               ; above or below the screen
    ld [bc], a
    inc c
    ld a, e
    ld [bc], a
    inc c
    ld a, [hl+]
    ld [bc], a
    inc c
    ld a, [hl+]
    ld [bc], a
    inc c
    jr .next_anchor

.off:
    inc hl
.off_y:
    inc hl
    inc hl
.next_anchor:
    dec d
    jr nz, .anchor
.hide_old:
    ; second layers left from before (no rebuild since) past the new ones
    ld h, b
    ld l, c

.hide:
    ld a, l
    cp $A0
    ret nc
    inc l
    inc l
    ld a, [hl+]
    bit 7, a
    ret z
    bit 3, [hl]
    ret z
    dec l
    dec l
    dec l
    xor a
    ld [hl+], a
    inc l
    inc l
    inc l
    jr .hide

; The game's sprites ($C000 to C) with each one's second layer right after it, moved up from the
; last; hWalkTail: the new end. Carry (nothing changed, BC kept) when they wouldn't all fit.
SECTION "layer interleave", ROMX[$7F8A], BANK[DX_LAYER_BANK]

InterleaveLayers:
    push bc
    ld d, HIGH(OvlAttr)
    ld l, 2
    ld b, 0                     ; 4 per second layer
.count:
    ldh a, [hWalkTail]
    cp l
    jr z, .counted
    ldh a, [hOvlAdd]
    add [hl]
    ld e, a
    ld a, [de]
    and a
    jr z, .uncounted
    ld a, b
    add 4
    ld b, a
.uncounted:
    ld a, l
    add 4
    ld l, a
    jr .count

.counted:
    ld a, b
    add c
    jr c, .full
    cp $A1
    jr nc, .full
    pop bc
    ldh [hWalkTail], a
    ld l, c                     ; HL: the end of the game's sprites not yet moved
    ld c, a                     ; BC: the end of where they go

.sprite:
    ld a, l
    cp c
    ret z                       ; the rest stay where they are (carry clear)
    sub 4
    ld l, a
    inc l
    inc l
    ldh a, [hOvlAdd]
    add [hl]
    ld e, a
    ld a, [de]
    dec l
    dec l
    and a
    jr z, .move
    ld e, a                     ; the second layer's palette and bank
    ld a, c
    sub 4
    ld c, a
    ld a, [hl+]                 ; Y
    ld [bc], a
    inc c
    ld a, [hl+]                 ; X
    ld [bc], a
    inc c
    ld a, [hl+]                 ; tile
    add LAYER_TILE
    ld [bc], a
    inc c
    ld a, [hl]                  ; flips and priority from the game's sprite
    and $E0
    or e
    ld [bc], a
    dec l
    dec l
    dec l
    ld a, c
    sub 3
    ld c, a

.move:
    ld a, c
    sub 4
    ld c, a
    ld a, [hl+]
    ld [bc], a
    inc c
    ld a, [hl+]
    ld [bc], a
    inc c
    ld a, [hl+]
    ld [bc], a
    inc c
    ld a, [hl]
    ld [bc], a
    dec l
    dec l
    dec l
    ld a, c
    sub 3
    ld c, a
    jr .sprite

.full:
    ; more than 40: the second layers go after, as many as fit
    pop bc
    scf
    ret

    ASSERT @ <= $8000

; The staff credits: a sprite's second layer is tile + $80, and SprCredW holds its attribute at that index; bit 4 there
; means a third one follows, tile + $50
SECTION "credits layers", ROMX[$7F4B], BANK[DX_LAYER_BANK]

CredLayers:
    ld l, 2                     ; the game's sprites' tiles (D = SprCredW's page still)
.layer:
    ldh a, [hWalkTail]
    cp l
    jp z, ColorOAMLayers.hide_old
    ld a, [hl]
    add CRED_LAYER
    call .put
    bit 4, e
    jr z, .next
    ld a, [hl]
    add $50
    call .put
.next:
    ld a, l
    add 4
    ld l, a
    jr .layer
; A = the layer's tile; E = its attribute afterwards (0 if there is none)
.put:
    ld e, a
    ld a, c
    cp $A0
    jr nc, .none                ; OAM full (bit 4 of $A0 is clear)
    ld a, [de]
    and a
    jr z, .none
    dec l
    dec l
    ld a, [hl+]                 ; Y
    ld [bc], a
    inc c
    ld a, [hl+]                 ; X
    ld [bc], a
    inc c
    ld a, e
    ld [bc], a
    inc c
    ld a, [de]
    ld e, a
    inc l
    ld a, [hl-]                 ; flips and priority from the game's sprite
    and $E0
    or e
    ld [bc], a
    inc c
    ret

.none:
    ld e, a
    ret

    ASSERT @ <= $7F8A
