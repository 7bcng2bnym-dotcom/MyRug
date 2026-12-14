import AppKit

/// Draws the wooden floor wallpaper. The rug pictures are in Resources/.
enum Art {
    private static func color(_ hex: UInt32, _ alpha: CGFloat = 1) -> CGColor {
        CGColor(red: CGFloat((hex >> 16) & 0xFF) / 255,
                green: CGFloat((hex >> 8) & 0xFF) / 255,
                blue: CGFloat(hex & 0xFF) / 255,
                alpha: alpha)
    }

    private static func canvas(_ width: Int, _ height: Int, _ draw: (CGContext) -> Void) -> CGImage {
        let context = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: 0,
                                space: CGColorSpace(name: CGColorSpace.sRGB)!,
                                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        draw(context)
        return context.makeImage()!
    }

    static func floor(width: Int, height: Int) -> CGImage {
        let shades: [UInt32] = [0xA9713D, 0x9C6636, 0xB27B45, 0x925E31, 0xA56D3A]
        return canvas(width, height) { c in
            let plank = CGFloat(height) / 14
            for row in 0..<14 {
                var x = -CGFloat.random(in: 0...400)
                while x < CGFloat(width) {
                    let length = CGFloat.random(in: 450...900)
                    let board = CGRect(x: x, y: CGFloat(row) * plank, width: length, height: plank)
                    c.setFillColor(color(shades.randomElement()!))
                    c.fill(board)
                    // grain
                    for _ in 0..<14 {
                        c.setFillColor(color(0x3A2110, 0.12))
                        c.fill(CGRect(x: board.minX + CGFloat.random(in: 0...length / 2),
                                      y: board.minY + CGFloat.random(in: 0...plank),
                                      width: CGFloat.random(in: length / 5...length / 2), height: 2))
                    }
                    c.setStrokeColor(color(0x3A2110, 0.7))
                    c.setLineWidth(3)
                    c.stroke(board)
                    x += length
                }
            }
        }
    }
}
