# MyRug

A cloth rug that lies on your Mac desktop. Drag it, fold it, and sweep your icons under it.
The app is written in Swift and uses only Apple frameworks.

![Seven rug designs](docs/rugs.jpg)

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

Pick one under "Rug design". All seven built-in rugs are drawn by code:
`tools/make_more_rugs.py` (ruby, rose, almond) and `tools/make_rugs.py` (the four faded ones).
"Use my own picture..." turns any image into the rug.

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

The idea comes from [Rug by siliconbag](https://github.com/siliconbag/under-the-rug), which was inspired by Terkel.
This is my own version, written after reading that project. A few lines match it,
so its MIT license is included in `THIRD_PARTY_LICENSE.txt`.
