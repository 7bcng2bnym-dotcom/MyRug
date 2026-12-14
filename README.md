# MyRug

A cloth rug that lies on your Mac desktop. Drag it, fold it, and sweep your icons under it.
The app is written in Swift and uses only Apple frameworks.

![Nine rug designs](docs/rugs.jpg)

## Build and run

You need a Mac with the Xcode Command Line Tools.

    xcode-select --install     # only once
    zsh build.sh
    open build/MyRug.app

If the installer says the software is not available, download the Command Line Tools from
https://developer.apple.com/download/all/

"Rug" appears in the menu bar. Right-clicking the rug opens the same menu.

## Use

- Drag the rug to pull or fold it. Scroll over it to rotate it.
- Before sweeping, turn off Use Stacks and set Sort By to None on your desktop.
- The first time, macOS asks to let MyRug control Finder. That is how it reads and moves icons.
  Without it you still have the rug, but no bumps and no sweeping.
- Use "Put icons back" and "Restore my wallpaper" before deleting the app.
- It works on the main screen only.

## Rugs

Pick one under "Rug design". Six rugs are drawn by code: `tools/make_more_rugs.py` (ruby and rose)
and `tools/make_rugs.py` (the four faded ones). "Use my own picture..." turns any image into the rug.

The other three are old artworks from rawpixel. Each of their pages there is marked **Public Domain**
under the **CC0** licence, which allows copying, changing and publishing them
([rawpixel's terms](https://www.rawpixel.com/services/user-terms/public-domain)). Checked on 14 December 2026.

| Menu name | Artwork | Changes | Source |
|---|---|---|---|
| Water lilies (Monet) | Claude Monet, bridge over a pond of water lilies, 1899 | resized | [rawpixel 3896220](https://www.rawpixel.com/image/3896220) |
| The Starry Night (Van Gogh) | Vincent van Gogh, The Starry Night, 1889 | resized | [rawpixel 537438](https://www.rawpixel.com/image/537438) |
| Meadow plants | Theo van Hoytema (1863-1917), "Bloemen en planten" (flowers and plants), original at the Rijksmuseum | paper margin cropped, two small insects painted out | [rawpixel 13737295](https://www.rawpixel.com/image/13737295) |

## How the code is split

| File | What it does |
|---|---|
| Sources/main.swift | Menu bar icon and menu |
| Sources/RugController.swift | Transparent window, mouse, 3D drawing |
| Sources/Cloth.swift | Physics: points, links, floor, folding |
| Sources/Bumps.swift | The domes over your icons |
| Sources/Desktop.swift | Asks Finder about icons (AppleScript) |
| Sources/Art.swift | Draws the wooden floor |

## Credit

The MIT license in `LICENSE` covers the code and the drawn rugs, not the three artworks above.

The idea comes from [Rug by siliconbag](https://github.com/siliconbag/under-the-rug), which was inspired by Terkel.
This is my own version, written after reading that project. A few lines match it,
so its MIT license is included in `THIRD_PARTY_LICENSE.txt`.
