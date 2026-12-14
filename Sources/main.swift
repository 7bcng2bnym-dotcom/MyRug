import AppKit
import UniformTypeIdentifiers

/// The app itself: the menu bar icon and everything in its menu.
final class AppDelegate: NSObject, NSApplicationDelegate, NSMenuDelegate {
    private var rug: RugController!
    private var statusItem: NSStatusItem!
    private var scanTimer: Timer?
    private let pictureKey = "picturePath"
    private let designKey = "rugDesign"
    private let designs = [("ruby", "Ruby scrolls"), ("rose", "Rose garden"),
                           ("red", "Faded red and navy"), ("navy", "Faded navy and red"),
                           ("teal", "Faded teal"), ("cream", "Faded cream"),
                           ("lilies", "Water lilies (Monet)"), ("starry", "The Starry Night (Van Gogh)"),
                           ("meadow", "Meadow plants")]
    private var currentDesign: String {
        let saved = UserDefaults.standard.string(forKey: designKey) ?? "ruby"
        return designs.contains(where: { $0.0 == saved }) ? saved : "ruby"
    }
    private let wallpaperKey = "previousWallpaper"

    func applicationDidFinishLaunching(_ notification: Notification) {
        guard let screen = NSScreen.screens.first else {
            NSApp.terminate(nil)
            return
        }
        rug = RugController(screen: screen)
        rug.menuProvider = { [weak self] in
            let menu = NSMenu()
            self?.fill(menu)
            return menu
        }
        loadPicture()

        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        statusItem.button?.title = "Rug"
        let menu = NSMenu()
        menu.delegate = self
        statusItem.menu = menu

        // show the rug first, then ask Finder (the first time, macOS asks for permission)
        DispatchQueue.main.asyncAfter(deadline: .now() + 1) { [weak self] in self?.findIcons() }
        scanTimer = Timer.scheduledTimer(withTimeInterval: 4, repeats: true) { [weak self] _ in
            if self?.rug.isResting == true { self?.findIcons() }
        }
    }

    private func findIcons() {
        guard let icons = Desktop.icons() else { return }
        let top = rug.screenSize.y
        rug.setBumps(icons.map { SIMD2<Float>(Float($0.x), top - Float($0.y)) })
    }

    private func findIconsSoon() {
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { [weak self] in self?.findIcons() }
    }

    // MARK: menu

    func menuNeedsUpdate(_ menu: NSMenu) {
        menu.removeAllItems()
        fill(menu)
    }

    private func fill(_ menu: NSMenu) {
        menu.autoenablesItems = false

        @discardableResult
        func add(_ title: String, _ action: Selector?, enabled: Bool = true) -> NSMenuItem {
            let item = NSMenuItem(title: title, action: action, keyEquivalent: "")
            item.target = self
            item.isEnabled = enabled
            menu.addItem(item)
            return item
        }

        add("Sweep icons under the rug", #selector(sweep))
        add("Put icons back", #selector(putBack), enabled: Desktop.hasSavedPositions)
        add("Drop the rug again", #selector(dropAgain))
        menu.addItem(.separator())
        let styles = NSMenu()
        styles.autoenablesItems = false
        let ownPicture = UserDefaults.standard.string(forKey: pictureKey) != nil
        for (file, title) in designs {
            if file == "red" || file == "lilies" { styles.addItem(.separator()) }
            let item = NSMenuItem(title: title, action: #selector(chooseDesign(_:)), keyEquivalent: "")
            item.target = self
            item.representedObject = file
            item.state = !ownPicture && file == currentDesign ? .on : .off
            styles.addItem(item)
        }
        add("Rug design", nil).submenu = styles
        add("Use my own picture…", #selector(choosePicture))
        menu.addItem(.separator())
        add("Wooden floor wallpaper", #selector(showFloor))
        add("Restore my wallpaper", #selector(restoreWallpaper),
            enabled: UserDefaults.standard.string(forKey: wallpaperKey) != nil)
        menu.addItem(.separator())
        if Desktop.permissionDenied {
            add("Allow Finder control: System Settings > Privacy & Security > Automation", nil, enabled: false)
        }
        add("Quit MyRug", #selector(quit))
    }

    // MARK: actions

    @objc private func sweep() {
        if Desktop.finderIsArranging {
            let alert = NSAlert()
            alert.messageText = "Finder is arranging your icons"
            alert.informativeText = "Right-click the desktop, turn off Use Stacks, and set Sort By to None. Then try again."
            NSApp.activate(ignoringOtherApps: true)
            alert.runModal()
            return
        }
        let c = rug.center
        Desktop.sweep(to: Int(c.x), Int(rug.screenSize.y - c.y))
        rug.dropAgain()
        findIconsSoon()
    }

    @objc private func putBack() {
        Desktop.putBack()
        findIconsSoon()
    }

    @objc private func dropAgain() { rug.dropAgain() }

    private func loadPicture() {
        if let path = UserDefaults.standard.string(forKey: pictureKey), show(NSImage(contentsOfFile: path)) { return }
        let builtIn = Bundle.main.url(forResource: currentDesign, withExtension: "jpg")
        if !show(builtIn.flatMap { NSImage(contentsOf: $0) }) {
            rug.setPicture(NSColor.brown, aspect: 2.0 / 3.0)
        }
    }

    private func show(_ image: NSImage?) -> Bool {
        guard let image, let pixels = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else { return false }
        rug.setPicture(pixels, aspect: Float(pixels.height) / Float(pixels.width))
        return true
    }

    @objc private func choosePicture() {
        NSApp.activate(ignoringOtherApps: true)
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.image]
        guard panel.runModal() == .OK, let url = panel.url else { return }
        UserDefaults.standard.set(url.path, forKey: pictureKey)
        loadPicture()
    }

    @objc private func chooseDesign(_ sender: NSMenuItem) {
        guard let name = sender.representedObject as? String else { return }
        UserDefaults.standard.set(name, forKey: designKey)
        UserDefaults.standard.removeObject(forKey: pictureKey)
        loadPicture()
    }

    @objc private func showFloor() {
        guard let screen = NSScreen.screens.first else { return }
        let scale = screen.backingScaleFactor
        let image = Art.floor(width: Int(screen.frame.width * scale), height: Int(screen.frame.height * scale))

        let folder = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("MyRug")
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let file = folder.appendingPathComponent("floor.png")
        guard let png = NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:]),
              (try? png.write(to: file)) != nil else { return }

        // remember the old wallpaper so it can be restored
        if UserDefaults.standard.string(forKey: wallpaperKey) == nil,
           let old = NSWorkspace.shared.desktopImageURL(for: screen), old.path != file.path {
            UserDefaults.standard.set(old.path, forKey: wallpaperKey)
        }
        try? NSWorkspace.shared.setDesktopImageURL(file, for: screen, options: [:])
    }

    @objc private func restoreWallpaper() {
        guard let screen = NSScreen.screens.first,
              let path = UserDefaults.standard.string(forKey: wallpaperKey) else { return }
        try? NSWorkspace.shared.setDesktopImageURL(URL(fileURLWithPath: path), for: screen, options: [:])
        UserDefaults.standard.removeObject(forKey: wallpaperKey)
    }

    @objc private func quit() { NSApp.terminate(nil) }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.accessory)
app.run()
