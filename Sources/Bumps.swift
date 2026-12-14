import simd

/// A soft dome over every desktop icon. It is added when the rug is drawn, not in the physics,
/// so the icons show as clean bumps and never wrinkle or shake the rug.
struct Bumps {
    let cell: Float = 4
    let columns: Int
    let rows: Int
    private var heights: [Float]

    init(size: SIMD2<Float>) {
        columns = Int(size.x / cell) + 3
        rows = Int(size.y / cell) + 3
        heights = [Float](repeating: 0, count: columns * rows)
    }

    mutating func setBumps(_ centers: [SIMD2<Float>], radius: Float = 36, height: Float = 20) {
        for i in heights.indices { heights[i] = 0 }
        for c in centers {
            let x0 = max(0, Int((c.x - radius) / cell)), x1 = min(columns - 1, Int((c.x + radius) / cell))
            let y0 = max(0, Int((c.y - radius) / cell)), y1 = min(rows - 1, Int((c.y + radius) / cell))
            if x0 > x1 || y0 > y1 { continue }
            for y in y0...y1 {
                for x in x0...x1 {
                    let d = simd_distance(SIMD2<Float>(Float(x), Float(y)) * cell, c) / radius
                    if d < 1 {
                        let i = y * columns + x
                        // icons that overlap make a taller pile
                        heights[i] = min(55, heights[i] + height * (1 - d * d))
                    }
                }
            }
        }
    }

    func height(at p: SIMD2<Float>) -> Float {
        let x = max(0, min(p.x / cell, Float(columns - 2)))
        let y = max(0, min(p.y / cell, Float(rows - 2)))
        let ix = Int(x), iy = Int(y)
        let fx = x - Float(ix), fy = y - Float(iy)
        let i = iy * columns + ix
        let low = heights[i] * (1 - fx) + heights[i + 1] * fx
        let high = heights[i + columns] * (1 - fx) + heights[i + columns + 1] * fx
        return low * (1 - fy) + high * fy
    }
}
