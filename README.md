# Picross 2 DX (English)

A Game Boy Color colorization of *Picross 2*, Jupiter and Nintendo's 1996 picture puzzle game for the Game Boy, released only in Japan. This patch goes on top of Zed's English translation. It colors the title, the menus, Mario's and Wario's puzzles, the maps and rooms between them, the clear screens, and the credits. The patched game plays on a Game Boy Color only. This is an IPS and BPS patch for the translated ROM.

<p align="center"><img src="picross2/images/title.png" width="320" height="288" alt="The title screen on parchment: PICROSS in cream letters on graph paper with blue squares, a red 2 with a small navy DX mark under it, Wario in a yellow cap with a purple W and purple overalls, and Mario in a tan pith helmet with blue eyes and white gloves."></p>

## Screenshots

<p align="center">
  <img src="picross2/images/easy_room.png" width="320" height="288" alt="Mario's study room: a walnut desk with gold plaques, a blue globe, a bookcase, and blue sky windows over an oak floor."><br>
  <em>Mario's study room, between puzzles.</em>
</p>

<p align="center">
  <img src="picross2/images/overworld.png" width="320" height="288" alt="Mario's expedition map: numbered stage pictures in green, blue, and sand on a brown map, with white paths and ? boxes."><br>
  <em>Mario's expedition map.</em>
</p>

<p align="center">
  <img src="picross2/images/stage_forest.png" width="320" height="288" alt="The forest stage room: Mario in khaki on grass between dark green trees, in front of two cream stone tablets."><br>
  <em>The forest stage room, with Mario between dark green trees.</em>
</p>

## Patching

The patch goes on top of Zed's English translation, so you need both. Zed asks that the translation patch be passed on only as it is, together with its text file, so it isn't included here.

1. Find your own copy of the ROM.
   - File: `Picross 2 (Japan) (SGB Enhanced).gb`
   - CRC32: `F5AA5902`
   - SHA-1: `57788519111cbe9e20b43d1935e9f52ae165e858`
2. Get Zed's translation, `Picross2.ips` (version 1.0, November 8, 2014), from [romhacking.net](https://www.romhacking.net/translations/2303/).
3. Apply `Picross2.ips` to the ROM. The result has CRC32 `8E0BC0FB` and SHA-1 `c91397fbfbd5760f69da3bcd1c0f066e711bf69c`.
4. Download `picross2-dx.bps` or `picross2-dx.ips` from the [latest release](https://github.com/DX-Patches/picross-2-dx/releases/latest). Use the BPS patch if your patcher supports it.
5. Apply it to the translated ROM with a patcher, such as [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) in a browser or [Floating IPS](https://github.com/Alcaro/Flips). The BPS patch refuses a ROM that isn't the translated one above. The IPS patch doesn't check.
6. Check the result. The build names it `picross2-dx.gbc`. The current build has CRC32 `50DF4CCF` and SHA-1 `c0043a5b7d1433f1ea26d4fbff99f22f4d0d3622`.

## Playing

The patched ROM is 512 KB, the same size as the original, and still uses the MBC1 mapper with its battery save. It needs a Game Boy Color, or an emulator or flash cart that runs Game Boy Color games. A Game Boy Advance plays Game Boy Color games too.

## Building

To build the patch yourself, see [BUILDING.md](picross2/BUILDING.md).

## Credits

- **Picross 2** by Jupiter and Nintendo
- **The English translation** by Zed (version 1.0, 2014)
- **RGBDS** by gbdev, the assembler and linker
- **mGBA** by endrift, the emulator it was tested in
- **PyBoy** by Mads Ynddal, the emulator that runs the random play and the title and portrait checks

## License

Picross 2 DX is free software under the [GNU General Public License, version 3 or later](LICENSE). Zed's translation patch isn't part of it.

Picross 2 DX isn't affiliated with Nintendo, Jupiter, or Zed.

---

*This project was made with AI assistance. For more information, see [my AI usage statement](https://github.com/cmyksoda/cmyksoda/blob/main/AI_USAGE.md).*
