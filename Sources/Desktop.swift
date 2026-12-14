import AppKit

/// A desktop icon. Finder measures from the top left corner of the screen.
struct DesktopIcon {
    let name: String
    let x: Int
    let y: Int
}

/// Asks Finder where the icons are, and moves them, using AppleScript.
enum Desktop {
    private static let savedKey = "iconPositions"
    private(set) static var permissionDenied = false

    private static func run(_ source: String) -> NSAppleEventDescriptor? {
        var error: NSDictionary?
        let result = NSAppleScript(source: source)?.executeAndReturnError(&error)
        if let error {
            let code = error[NSAppleScript.errorNumber] as? Int
            permissionDenied = code == -1743
            NSLog("Finder script failed with error %d", code ?? 0)
            return nil
        }
        permissionDenied = false
        return result
    }

    static func icons() -> [DesktopIcon]? {
        let script = """
        tell application "Finder"
            set theNames to name of every item of desktop
            set theSpots to desktop position of every item of desktop
            return {theNames, theSpots}
        end tell
        """
        guard let reply = run(script), let names = reply.atIndex(1), let spots = reply.atIndex(2) else { return nil }
        var result: [DesktopIcon] = []
        for i in stride(from: 1, through: names.numberOfItems, by: 1) {
            guard let name = names.atIndex(i)?.stringValue,
                  let spot = spots.atIndex(i),
                  let x = spot.atIndex(1)?.int32Value,
                  let y = spot.atIndex(2)?.int32Value,
                  x >= 0, y >= 0 else { continue }
            result.append(DesktopIcon(name: name, x: Int(x), y: Int(y)))
        }
        return result
    }

    private static func move(_ icons: [DesktopIcon]) -> Bool {
        if icons.isEmpty { return true }
        var lines = ["tell application \"Finder\""]
        for icon in icons {
            let name = icon.name
                .replacingOccurrences(of: "\\", with: "\\\\")
                .replacingOccurrences(of: "\"", with: "\\\"")
            lines.append("try")
            lines.append("set desktop position of item \"\(name)\" of desktop to {\(icon.x), \(icon.y)}")
            lines.append("end try")
        }
        lines.append("end tell")
        return run(lines.joined(separator: "\n")) != nil
    }

    /// With Stacks or sorting on, Finder puts icons straight back where they were.
    static var finderIsArranging: Bool {
        CFPreferencesAppSynchronize("com.apple.finder" as CFString)
        let view = UserDefaults(suiteName: "com.apple.finder")?.dictionary(forKey: "DesktopViewSettings")
        let group = view?["GroupBy"] as? String ?? "None"
        let arrange = (view?["IconViewSettings"] as? [String: Any])?["arrangeBy"] as? String ?? "none"
        return group != "None" || !(arrange == "none" || arrange == "grid")
    }

    static var hasSavedPositions: Bool {
        UserDefaults.standard.dictionary(forKey: savedKey) != nil
    }

    /// Pile every icon around one spot. The old positions are saved first.
    static func sweep(to x: Int, _ y: Int) {
        guard let current = icons() else { return }
        var saved = UserDefaults.standard.dictionary(forKey: savedKey) as? [String: [Int]] ?? [:]
        for icon in current where saved[icon.name] == nil {
            saved[icon.name] = [icon.x, icon.y]
        }
        UserDefaults.standard.set(saved, forKey: savedKey)

        var pile: [DesktopIcon] = []
        for (k, icon) in current.enumerated() {
            // a spiral, so the icons spread evenly
            let angle = Double(k) * 2.39996
            let radius = 13 * Double(k).squareRoot()
            pile.append(DesktopIcon(name: icon.name,
                                    x: x + Int(radius * cos(angle)),
                                    y: y + Int(radius * sin(angle))))
        }
        _ = move(pile)
    }

    static func putBack() {
        guard let saved = UserDefaults.standard.dictionary(forKey: savedKey) as? [String: [Int]] else { return }
        let icons = saved.compactMap { entry -> DesktopIcon? in
            entry.value.count == 2 ? DesktopIcon(name: entry.key, x: entry.value[0], y: entry.value[1]) : nil
        }
        // forget the old positions only if Finder accepted them
        if move(icons) { UserDefaults.standard.removeObject(forKey: savedKey) }
    }
}
