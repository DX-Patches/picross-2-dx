; Picross 2 DX (EN) - shared constants and WRAM layout.

DEF rVBK  EQU $FF4F
DEF rLCDC EQU $FF40
DEF rBCPS EQU $FF68
DEF rBCPD EQU $FF69
DEF rOCPS EQU $FF6A
DEF rOCPD EQU $FF6B

DEF rROMB EQU $2000

; Original Picross 2 ROM addresses & WRAM
DEF wCurBank     EQU $C312
DEF wShadowLcdc  EQU $C32D
DEF wShadowBgp   EQU $C32E
DEF wGameScx     EQU $C331 ; the game's scroll and window for the frame: SCX, SCY, WX, WY
DEF wGameScy     EQU $C332
DEF wVblankCame  EQU $C338 ; non-zero once a VBlank has come since the game's wait for one began
DEF wStatCount   EQU $C33A ; the game counts its line interrupts
DEF wSplitScreen EQU $C33B ; non-zero on screens whose LYC handler switches tile data mid-frame
DEF wSgbFlag     EQU $C33C
DEF wDisableVbl  EQU $C33D
DEF wCharacter   EQU $D6A4 ; whose half is on: 0 Mario's, 1 Wario's
DEF wRoom        EQU $D6CE ; the stage room, 0 to 9

; where the game's sprite clear stops, ^ $A0 (0: the 40 sprites' end): the title's overlays, or the portrait's whole
; list. An SGB-only byte of the game's; the third clear ($06AC) wipes $C0A0-$C0FF
DEF wOamKeep EQU $C33E

; a delay round with no DX work: the rounds (10 cycles) of DX time its count leaves out, the hook's whole time
; (DelayHook, FarCall and DelayWork's way to its plain count, 140 cycles) less the game's own ld de (3). VBlanks cost
; nothing: DX work before the game's line-0 HBlank wait adds multiples of its 7-cycle look, or TailRepay repays it
DEF DELAY_PLAIN EQU 14

; The VBlank's tail repay (TailRepay): its stub's own time past the tail's 30 nops, in rounds,
; and the lines past line 0 it looks up (more go by the engine's own time)
DEF TAIL_ROUNDS  EQU 18
; A new screen's FadeIn hook (ApplyScreen): its way in and out, in rounds, less FadeIn's own check
DEF APPLY_ROUNDS EQU 12
DEF TAIL_LINES   EQU 22

; A music VBlank's engine cap (MusicCap): lines from 144 it covers, and the cycles from the
; engine's end (mid-line) to the driver's start, less the original's start past line 0
DEF MUSIC_CAP_LINES EQU 50
DEF MUSIC_CAP_K     EQU 607
; a split screen's (title's) driver starts later, from its own STAT: its cap reads this many lines on
DEF SPLIT_CAP_LINES EQU 4

DEF OAM_OFF_SKIP EQU 16 ; bytes the screen-off clear skips (OamClearOff): the way there costs their time
DEF OamDma       EQU $FF80

; Free WRAM reclaimed from dead 16-byte SGB packet buffer ($C33F-$C34E)
DEF wDxTheme     EQU $C33F ; resolved DX theme ID (0..NUM_THEMES-1)
DEF wDxLastBgp   EQU $C340 ; last applied BGP
DEF wDxPalLo     EQU $C341 ; ptr to 5*128B palettes in DX_PAL_BANK
DEF wDxPalHi     EQU $C342
DEF wDxSprHi     EQU $C343 ; high byte of page-aligned 256B OAM table in DX_ENGINE_BANK
DEF wDxInitDone  EQU $C344 ; $A5 once initialized
DEF wDxSetup     EQU $C345 ; non-zero from FadeIn's hook until the first delay round sets the screen up
DEF wDxForcePal  EQU $C346 ; non-zero forces palette reload in VBlank
DEF wDxLutHi     EQU $C347 ; non-zero = high byte of 256B tile-ID -> attr LUT (for scrolling rooms)
DEF wDxScrollRow EQU $C348 ; the next half-row LutRefresh takes (0..37)
DEF wDxScreenRaw EQU $C349 ; raw C screen ID passed to FadeIn

; The ROM keeps its size: DX's parts sit in the banks' free space, and in bank $05, which held the Super Game Boy
; border. The DX banks here and below say what DX has there and, where it's known, where the free space starts
DEF DX_ENGINE_BANK  EQU $14 ; the engine, maps and tables (free from $6200)
DEF DX_PAL_BANK     EQU $05 ; the palette upload and the fade palettes (the whole bank)
DEF DX_LOCKOUT_BANK EQU $1B ; the lockout screen, then the title's tiles (free from $64C1)

DEF rSCY   EQU $FF42
DEF rSCX   EQU $FF43
DEF rWY    EQU $FF4A
DEF rWX    EQU $FF4B
DEF rIF    EQU $FF0F
DEF rIE    EQU $FFFF
DEF rLY    EQU $FF44
DEF rSTAT  EQU $FF41
DEF rSVBK  EQU $FF70
DEF rHDMA1 EQU $FF51
DEF rHDMA2 EQU $FF52
DEF rHDMA3 EQU $FF53
DEF rHDMA4 EQU $FF54
DEF rHDMA5 EQU $FF55

; The title's palette changes partway down the screen, each in rows where no cell uses the palette (TitleStat)
DEF wDxSwap     EQU $C34A ; non-zero while the title's mid-frame palette swap is on
DEF wDxStep     EQU $C34B ; fade step (0..4) of the palettes now shown
DEF wDxSwapIdx  EQU $C34C ; next entry of the swap list this frame
DEF rLYC        EQU $FF45
DEF wGameLyc    EQU $C335 ; the game's LYC, set again every VBlank
DEF wDxSwapList EQU $D000 ; WRAM bank 2, one page per fade step: count, then {LYC, BCPS, 8 bytes}

DEF DX_SETUP_BANK EQU $18 ; the setup's WRAM helpers' image (free from $7E34)
DEF DX_THEME_BANK EQU $1A ; ResolveTheme (free from $7E34)

; WRAM bank 2, 1 KB: a map on its way into VRAM (the setup helpers at $D500)
; $5000 above VRAM's $8800, so PortraitTile's offset (a tile's address less $8830, mod $200) is right for both
DEF wSetupBuf EQU $D800

DEF DX_REST_BANK     EQU $03   ; the resting face's recolored tiles and hashes (free from $7444)
DEF wOamNext         EQU $C311 ; the game's next free shadow-OAM byte
; its one routine that writes sprites there, a byte at a time (nothing else runs in $34xx)
DEF SPRITE_CODE      EQU $3413
DEF wDxPortrait      EQU $C34D ; non-zero on screens whose portrait is recolored into VRAM bank 1
DEF wDxPortGeneric   EQU $C34E ; non-zero while the portrait shows a picture its zones don't fit
DEF wCopyBank        EQU $C316 ; the game's copy routine ($063D) keeps its source bank here
DEF DX_PORTRAIT_BANK EQU $1C   ; the portrait's code and masks (free from $7400)
DEF PORTRAIT_FIRST   EQU $8830 ; tiles $83-$9F

DEF DX_PICTURE_BANK EQU $03 ; the STAGE CLEAR!! and How to Play figures' tiles
DEF DX_ROOM_BANK    EQU $1D ; Wario's room palettes (free from $7800)
DEF DX_SIGN_BANK    EQU $02 ; the EXIT sign's palette in Wario's rooms (free from $7E9E)
DEF DX_GAMESEL_BANK EQU $12 ; Game Select's two sides (free from $7E34)
DEF DX_CHAMBER_BANK EQU $1F ; theme 16's: Wario's beach sign, the sphinx picture (free from $7ED5)
DEF DX_WALK_BANK    EQU $08 ; Wario's recolored walking tiles (free from $7952)
DEF DX_WAVE_BANK    EQU $10 ; the wave's recolored tiles (free from $7E80)
DEF DX_LAYER_BANK   EQU $13 ; two-layer sprites: code and tables (free from $78FE)
DEF DX_DESK_BANK    EQU $0D ; the desk figures in Quick Picross (free from $7C00)
DEF DX_PICDATA_BANK EQU $04 ; recolored copies of the portrait's pictures (free from $7560)

; HRAM the game never uses ($FF8A-$FFF9 stay zero through play, clears and menus)
DEF hHashPending EQU $FF8A       ; a known picture's tile hashes still go into hHash (idle time)
DEF hScanHold    EQU $FF8B       ; frames the portrait scan waits while the game copies a known picture
DEF hWinFill     EQU $FF8C       ; the value VRAM bank 1's $9C00 map holds throughout ($FE: unknown)
; 2 bytes: delay iterations the screen's setup took, still to come off rounds
; (both below the boot's stack, which reaches $FFEC before SP moves)
DEF hDebt        EQU $FF8D
; 0, 1 + wCharacter in the stage rooms both of them walk, DATASEL_OBJ, or 64 on on the STAGE CLEAR!! screens
; (where WriteCharObj finds their sprites' palettes)
DEF hCharObj     EQU $FF8F
DEF hOamDirty    EQU $FF90       ; the game rebuilt its sprites since they were last colored
DEF hCopyNew     EQU $FF91       ; the game copied tiles since the portrait engine last looked
DEF hCopySrc     EQU $FF92       ; their source (bank in wCopyBank)
DEF hScan        EQU $FF94       ; the portrait tile the engine checks next (3-31, tile $80 + n)
DEF hForce       EQU $FF95       ; tiles still to recolor whatever their content (a new picture)
DEF hOamHeld     EQU $FF96       ; this VBlank leaves the hardware's sprites as they are
DEF hOamHeldLast EQU $FF97       ; the last such VBlank held them too
DEF hVblDiv      EQU $FF98       ; DIV when the VBlank engine started
DEF hDelayDiv    EQU $FF99       ; DIV when DX work in the game's delay loop started
DEF hDelayMode   EQU $FF9A       ; non-zero while that work runs (time by DIV, not by the frame)
DEF hDelayCount  EQU $FF9B       ; 2 bytes, the round's count being worked out
DEF hPicLen      EQU $FF9D       ; a known picture's recolored copy waits for VBlank: its 16-byte blocks
DEF hPicSrc      EQU $FF9E       ; and its address (DX_PICDATA_BANK, 16-aligned)
DEF hPicDst      EQU $FFA0       ; and VRAM destination (tile $80's hash slot, never used)
DEF hPicHdr      EQU $FFA2       ; and its hashes (tiles $81-$82's slots, never used)
DEF hPicFirst    EQU $FFA4       ; the first and last portrait slots it covers
DEF hPicLast     EQU $FFA5
DEF rDIV         EQU $FF04
DEF hHash        EQU $FFA0       ; 2 bytes per tile $80-$9F: what bank 0 held when last recolored
DEF hTileBuf     EQU $FFE0       ; 16 bytes, a tile being recolored
; non-zero on Wario's walking screens (his tiles in VRAM bank 1); bit 3: the maps, bit 4: the credits, bit 2: the
; portrait's overlays, with bit 7 while they have a set of their own; bit 5: Quick Picross (quick.asm), with bit 6
; while its lists have lent slots
DEF hWalk        EQU $FFF0
DEF hTileGeneric EQU $FFF2       ; PortraitTile: this tile takes one 8-byte table for all its rows
DEF hWalkTail    EQU $FFF1       ; ColorOAMLayers: the tile byte of the first slot after the game's sprites
DEF hGsRow       EQU $FFF3       ; Game Select: next row of columns 0-7 to rewrite (18 = done)
DEF hGsSide      EQU $FFF4       ; Game Select: whose layout columns 0-7 hold (1 Mario, 2 Wario, 0 unknown)
DEF hWinCopy     EQU $FFF5       ; SetupWork: the $9C00 map shows this screen too (copy the attributes)
DEF hSetupLast   EQU hDelayDiv   ; (while SetupWork runs) DIV when last counted
DEF hSetupNet    EQU hDelayCount ; (while SetupWork runs) 2 bytes: DIV steps of setup, interrupts left out
DEF hAnchors     EQU $FFF7       ; 2 bytes: ColorOAMLayers' sprites that belong to the background (hWalk bit 1)
DEF FACE_TILE    EQU $C0         ; Wario's Quick Picross portrait's sprites (VRAM bank 1)
DEF DATASEL_OBJ  EQU 4           ; hCharObj on DATA SELECT (WriteDataSel)
DEF hOvlAdd      EQU $FFF9       ; ColorOAMLayers looks a tile's second layer up at OvlAttr[tile + this]

DEF DX_CRED_BANK   EQU $19 ; Wario's recolored credits tiles (free from $77F0)
DEF DX_MWALK_BANK  EQU $0E ; Mario's recolored walking tiles (free from $7C00)
DEF DX_MWALK2_BANK EQU $0F ; and their second layers (free from $7C00)
DEF DX_MCRED_BANK  EQU $1E ; Mario's recolored credits tiles (free from $7B80)
DEF DX_MCRED2_BANK EQU $07 ; and their second layers (free from $7CC8)

; The portrait's overlay sprites (overlay.asm): code and tables, and their tiles in two banks
DEF DX_OVL_BANK     EQU $09 ; (from $7D69, after the game's last sprite list)
DEF DX_OVLT_BANK    EQU $11 ; (from $7E00)
DEF DX_OVLT2_BANK   EQU $19 ; (from $7E00)
DEF DX_OVLP_BANK    EQU $1E ; the lists of the pictures with zones of their own (from $7B80 to $7C00)
DEF DX_OVLE_BANK    EQU $17 ; the list's building and putting in, slot marks (free from $7E34)
DEF DX_WAIT_BANK    EQU $08 ; a waiting picture's sprites, a part a VBlank (from $7F90)
DEF DX_SPLIT_BANK   EQU $1B ; the BGM list's second set of sprites (free from $7F83)
DEF DX_RESET_BANK   EQU $0E ; the button reset (free from $7FB0)
DEF DX_RESTART_BANK EQU $04 ; and the game's start after it (free from $7FC0)
DEF FIRST_OVL_SLOT  EQU $84 ; the portrait tiles that may take an overlay ($83 is the empty corner)
DEF LAST_OVL_SLOT   EQU $9F
DEF MAX_OVL         EQU 15  ; sprites in the list at most (a known picture needs 15)

; Their state, where the game never writes (past the shadow OAM's 40 sprites it does: on Quick Picross, with a tall
; pile of boards, its list runs over)
DEF wHammerAt  EQU $CB9F                  ; QuickOam: the hammer's sprite that comes before Wario's, 0 none
; per slot $84-$9F: its sprite's tile less OVL_TILE - 1 (0 none), bit 7 while it waits to be looked up
DEF wOvlCache  EQU $CBA0
DEF wOvlCount  EQU $CBBC                  ; sprites in the list
; non-zero once the shadow OAM has the list of a looked-up cache (Quick Picross: its page)
DEF wOvlReady  EQU $CBBD
DEF wOvlPicSrc EQU $CBBE                  ; 2 bytes: the waiting picture the cache answers to
DEF wOvlWait   EQU $CBC0                  ; VBlanks that picture has waited
DEF PIC_WAIT   EQU 20                     ; and how many it does at the most (busy play on Quick Picross takes up to 8)
DEF OVL_PARTS  EQU 4                      ; from this many on, VBlank does the work no idle time came for (OvlWaiting)
DEF wOvlDirty  EQU $CBC1                  ; bit 0: slots to look up, bit 1: the list to build
DEF wOvlList   EQU $CBC2                  ; MAX_OVL OAM entries
DEF wOvlBase   EQU wOvlList + 4 * MAX_OVL ; the shadow OAM's low byte where they last went
; Quick Picross: the pages with the waiting picture's sprites, their high bytes ORed together
DEF wPicReady  EQU wOvlBase + 1

; OvlAttr offset (hOvlAdd) for walking Mario; Wario walking uses 0, and the credits have their own page (CredLayers).
; (walk.py chose them so no screen's other sprites land on another's entries; build.py checks)
DEF MARIO_OVL  EQU $4A
DEF hOamSeen   EQU $FFF6 ; wOamNext when the sprites were last colored (mid-build: nothing new since)
DEF GLOBE_TILE EQU $F0   ; the study room globe's sprites (VRAM bank 1, unused there)
DEF WAVE_TILE  EQU $37   ; the walking figures' wave after a solved puzzle: nine tiles

; a walking figure's second layer is its tile + $84 in VRAM bank 1 (the study room's globe has cells at $BA, $BB, $C6
; and $C8 there), in the credits its tile + $80
DEF LAYER_TILE EQU $84
DEF CRED_LAYER EQU $80

DEF DX_TITLE_BANK     EQU $1B ; the title's Bank-1 tiles
DEF DX_TITLE_MAP_BANK EQU $04 ; its maps and attributes
DEF DX_ROOMLUT_BANK   EQU $15 ; the stage rooms' own LUT cells (free from $7ED0)

; Easy's BGM list takes 37 of the 40 sprites, so the screen has two sets while it's open (OvlSplit): the portrait's,
; which VBlank puts in, and the list with the rest, put in at line 47
DEF wSplitTop  EQU $C400
DEF wSplitRest EQU $C500

; Quick Picross's sprites (quick.asm)
DEF DX_QUICK_BANK    EQU $17 ; (after three of the bank's maps, $6A34-$6BFF, $6E34-$6FFF and $7A34-$7BFF)
DEF DX_QUICKSET_BANK EQU $0A ; its setup, the line interrupt's part and the palettes (free from $7D00)
DEF DX_FACE_BANK     EQU $1A ; tiles of the sprites over Wario's time-up face (free from $7A34 to $7C00)
DEF DX_FACE2_BANK    EQU $19 ; and over his face at the end (free from $7F50)
DEF QUICK_LINES      EQU 24  ; lines QuickOam takes at the most
DEF MAX_LATE         EQU 12  ; slots lent at the most

; Work RAM the game leaves alone there: $CA3A-$CD63 and $CF2F-$D22E (a solved round's picture fills the rest from $C400)

; the attribute of each of the game's tiles ($00-$9F, at QUICK_TILE + the tile; 0: not shown, or his lids), and the desk
; tiles' second layers' ($30 on) at DESK_LAYERS
DEF wSprQuick      EQU $CF00
DEF QUICK_TILE     EQU $60
DEF DESK_LAYERS    EQU $40
DEF SPR_QUICK_SIZE EQU $C0
DEF wQuickA        EQU $CC00 ; two finished lists, each with the sprites below line 48 at $A0-$FF
DEF wQuickB        EQU $D100
; per list (page A first): the first lent slot's address in the hardware's sprites, and how many are lent
DEF wLateAt        EQU $CD50
DEF wLateCount     EQU $CD52
; the page the next list stays out of: the one the hardware last got, while slots are lent
DEF wQuickShown    EQU $CD54
DEF wQuickTaken    EQU $CD55 ; non-zero: this VBlank has noted it already
DEF wLateLeft      EQU $CD56
DEF wLateSp        EQU $CD57 ; 2 bytes
; the sprites of the portrait's list before its upper rows (his eyes and the bottom row)
DEF wOvlFirst      EQU $CD59
DEF wOvlEyes       EQU $CD5D ; how many of those are his eyes
DEF wUpEnd         EQU $CD5A ; QuickOam: where the sprites above line 48 end, and those below
DEF wLowEnd        EQU $CD5B
DEF wLid           EQU $CD5C ; and the first tile of his lids that came ($FF: their second set)
; the desk sprite (its tile byte) whose second layer goes in later, 0 none; its attribute; and the tile of another such
; sprite that came after it
DEF wPutOff        EQU $CD5E
DEF wPutOffAttr    EQU $CD5F
DEF wPutOffNext    EQU $CD60
; per list, the pose of the lady at Mario's desk (0 none, 1 standing, 2 with the tablet, 3 arms folded) or of Wario at
; his (0 at rest, else his side tile less WARIO_POSE), and the one whose tiles are in (LadyPose)
DEF wLadyPose      EQU $CD61
DEF wLadyShown     EQU $CD63
; OBJ 1's first color, and BG 3's third, with auto-increment
DEF rOCPS_LADY     EQU $80 | (1 * 8 + 2)
DEF rBCPS_LADY     EQU $80 | (3 * 8 + 4)
DEF LADY_STEP      EQU 26    ; bytes a pose and fade step of the lady has in LadyLists (build.py: lady_lists)
DEF LADY_ROUNDS    EQU 38    ; rounds of the delay loop the changes take, less what line 47 gives back

; the line interrupt's part's image (after one of the game's maps, $5634-$57FF)
DEF DX_LATE_BANK     EQU $13
; the lady's part's, and her colors (after two more, $6234-$63FF and $6634-$67FF; and "dx clears" at $7234-$73FF)
DEF DX_LINES_BANK    EQU $1C
; her tiles and their way in (after two of the game's maps, $7034-$71FF and $7C34-$7DFF)
DEF DX_LADY_BANK     EQU $10
DEF DX_LADYCELL_BANK EQU $06                 ; LadyCells (free from $7FAD)
DEF WARIO_CELLS      EQU $9800 + 3 * 32 + 14 ; the first of the map cells behind Wario at his desk
DEF wWarioSprites    EQU wOvlList            ; the sprites over Wario's portrait (his screen has no overlays)
DEF DESK_LAYER       EQU $20                 ; a desk tile's second layer, in VRAM bank 1

; a stage room's tile-ID -> attr LUT with its own cells (a solved puzzle's picture reaches from $C400 to $CA39 at
; most); on the figures' screens and DATA SELECT, the sprites over them (ColorOAMLayers' list)
DEF wRoomLut EQU $CC00
