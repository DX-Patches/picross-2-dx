INCLUDE "common.inc"

; The stage rooms' tile-ID -> attr LUT, built in WRAM (wRoomLut): the shared LUT plus each room's own cells
; (the EXIT sign's post and arrow tip, tiles other rooms use for scenery, and the sea in Wario's beach).
; The room reads it via AttrLut at setup and LutRefresh while scrolling. From SetupWork, after Room.
SECTION "room luts", ROMX[$7ED0], BANK[DX_ROOMLUT_BANK]
RoomLut::
    ld a, [wDxTheme]
    sub 11
    cp 6
    ret nc

    ; the shared LUT, from its runs
    ld de, StageLutRuns
    ld hl, wRoomLut
.run:
    ld a, [de]
    inc de
    ld b, a
    ld a, [de]
    inc de

.fill:
    ld [hl+], a
    dec b
    jr nz, .fill
    ld a, l
    and a
    jr nz, .run

    ; the room's own cells: Mario's rooms 0-9, then Wario's
    ld a, [wCharacter]
    and a
    ld a, [wRoom]
    jr z, .mario
    add 10
.mario:
    cp 20
    ret nc
    add a
    add LOW(RoomCells)
    ld l, a
    ld a, 0
    adc HIGH(RoomCells)
    ld h, a
    ld a, [hl+]
    ld d, [hl]
    ld e, a
    or d
    ret z

    ; a count, then {first tile, tiles, attr} (runs end by $FF)
    ld a, [de]
    inc de
    ld b, a
.cell:
    ld h, HIGH(wRoomLut)
    ld a, [de]
    inc de
    ld l, a
    ld a, [de]
    inc de
    ld c, a
    ld a, [de]
    inc de

.same:
    ld [hl+], a
    dec c
    jr nz, .same
    dec b
    jr nz, .cell
    ret

INCLUDE "rooms_data.inc"
    ASSERT @ <= $8000
