import Foundation
import simd

// The physics. No AppKit here: just points, links between them, and a floor.
// Coordinates are screen points: x to the right, y up, z towards you. The floor is z = 0.

/// A rug is a grid of points. Links keep neighbours at their original distance.
/// This technique is called Position Based Dynamics (PBD).
final class Cloth {
    private struct Link {
        let a: Int
        let b: Int
        let rest: Float
        let stiffness: Float
    }

    // Numbers worth playing with
    private let substeps = 8
    private let gravity: Float = 2500
    private let airDamping: Float = 0.995
    private let settleDamping: Float = 0.8   // used 1.5 s after you let go, to stop any trembling
    private let floorFriction: Float = 0.2
    private let bendStiffness: Float = 0.01

    let nx: Int
    let ny: Int
    let width: Float
    let height: Float
    let bounds: SIMD2<Float>

    private(set) var pos: [SIMD3<Float>]
    private var prev: [SIMD3<Float>]
    private var links: [Link] = []

    private(set) var grabbed: Int?
    var grabTarget = SIMD3<Float>(0, 0, 0)
    /// How far the fastest point moved during the last frame.
    private(set) var movement: Float = 0
    private var framesFree = 0

    private let spacing: Float
    private let thickness: Float
    private let gridColumns: Int
    private let gridRows: Int
    private var head: [Int]
    private var next: [Int]

    init(width: Float, height: Float, columns: Int, bounds: SIMD2<Float>) {
        nx = columns
        ny = max(2, Int(Float(columns - 1) * height / width + 0.5) + 1)
        self.width = width
        self.height = height
        self.bounds = bounds
        let sx = width / Float(nx - 1)
        let sy = height / Float(ny - 1)
        spacing = max(sx, sy)
        thickness = 0.8 * min(sx, sy)
        gridColumns = Int(bounds.x / thickness) + 1
        gridRows = Int(bounds.y / thickness) + 1
        head = [Int](repeating: -1, count: gridColumns * gridRows)
        next = [Int](repeating: -1, count: nx * ny)

        pos = [SIMD3<Float>](repeating: SIMD3<Float>(0, 0, 0), count: nx * ny)
        prev = pos

        let diagonal = (sx * sx + sy * sy).squareRoot()
        for j in 0..<ny {
            for i in 0..<nx {
                let a = index(i, j)
                // structure
                if i + 1 < nx { links.append(Link(a: a, b: index(i + 1, j), rest: sx, stiffness: 1)) }
                if j + 1 < ny { links.append(Link(a: a, b: index(i, j + 1), rest: sy, stiffness: 1)) }
                // shear
                if i + 1 < nx && j + 1 < ny {
                    links.append(Link(a: a, b: index(i + 1, j + 1), rest: diagonal, stiffness: 0.5))
                    links.append(Link(a: index(i + 1, j), b: index(i, j + 1), rest: diagonal, stiffness: 0.5))
                }
                // bending
                if i + 2 < nx { links.append(Link(a: a, b: index(i + 2, j), rest: 2 * sx, stiffness: bendStiffness)) }
                if j + 2 < ny { links.append(Link(a: a, b: index(i, j + 2), rest: 2 * sy, stiffness: bendStiffness)) }
            }
        }
    }

    func index(_ i: Int, _ j: Int) -> Int { j * nx + i }

    // MARK: placing

    /// Lay the rug flat above the floor, ready to fall.
    func layout(center: SIMD2<Float>, angle: Float, drop: Float) {
        let c = cos(angle), s = sin(angle)
        for j in 0..<ny {
            for i in 0..<nx {
                let u = Float(i) / Float(nx - 1) - 0.5
                let v = Float(j) / Float(ny - 1) - 0.5
                let lx = u * width, ly = v * height
                let p = SIMD3<Float>(center.x + lx * c - ly * s, center.y + lx * s + ly * c, drop)
                pos[index(i, j)] = p
                prev[index(i, j)] = p
            }
        }
        grabbed = nil
        framesFree = 0
    }

    func pose() -> (center: SIMD2<Float>, angle: Float) {
        var sum = SIMD3<Float>(0, 0, 0)
        for p in pos { sum += p }
        sum /= Float(pos.count)
        var axis = SIMD3<Float>(0, 0, 0)
        for j in 0..<ny { axis += pos[index(nx - 1, j)] - pos[index(0, j)] }
        return (SIMD2<Float>(sum.x, sum.y), atan2(axis.y, axis.x))
    }

    func rotate(by angle: Float) {
        let center = pose().center
        let c = cos(angle), s = sin(angle)
        func turn(_ p: SIMD3<Float>) -> SIMD3<Float> {
            let x = p.x - center.x, y = p.y - center.y
            return SIMD3<Float>(center.x + x * c - y * s, center.y + x * s + y * c, p.z)
        }
        framesFree = 0
        for i in pos.indices {
            pos[i] = turn(pos[i])
            prev[i] = turn(prev[i])
        }
    }

    // MARK: grabbing

    /// The topmost point of the rug under the mouse, if any.
    func pick(_ m: SIMD2<Float>) -> Int? {
        let reach = spacing * 0.8
        var best: Int?
        var bestZ = -Float.greatestFiniteMagnitude
        for i in pos.indices {
            let dx = pos[i].x - m.x, dy = pos[i].y - m.y
            if dx * dx + dy * dy < reach * reach && pos[i].z > bestZ {
                best = i
                bestZ = pos[i].z
            }
        }
        return best
    }

    func grab(_ i: Int, lift: Float) {
        grabbed = i
        grabTarget = pos[i] + SIMD3<Float>(0, 0, lift)
    }

    func letGo() {
        grabbed = nil
        framesFree = 0
    }

    // MARK: simulation

    func step(dt: Float) {
        framesFree = grabbed == nil ? framesFree + 1 : 0
        let before = pos
        let h = dt / Float(substeps)
        for _ in 0..<substeps { substep(h) }
        var fastest: Float = 0
        for i in pos.indices { fastest = max(fastest, simd_length(pos[i] - before[i])) }
        movement = fastest
    }

    private func substep(_ h: Float) {
        // 1. keep moving, and fall
        let fall = SIMD3<Float>(0, 0, -gravity * h * h)
        let limit = thickness * 0.5
        let damping = framesFree > 90 ? settleDamping : airDamping
        for i in pos.indices {
            var v = (pos[i] - prev[i]) * damping
            let speed = simd_length(v)
            if speed > limit { v *= limit / speed }
            prev[i] = pos[i]
            pos[i] += v + fall
        }

        // 2. the held point follows the mouse
        if let g = grabbed {
            var d = grabTarget - pos[g]
            let distance = simd_length(d)
            if distance > 5 { d *= 5 / distance }
            pos[g] += d
        }

        // 3. links pull neighbours back to their distance
        let held = grabbed ?? -1
        for _ in 0..<2 {
            for link in links {
                let d = pos[link.b] - pos[link.a]
                let length = simd_length(d)
                if length < 0.0001 { continue }
                let fix = d * ((length - link.rest) / length * link.stiffness * 0.5)
                if link.a == held {
                    pos[link.b] -= fix * 2
                } else if link.b == held {
                    pos[link.a] += fix * 2
                } else {
                    pos[link.a] += fix
                    pos[link.b] -= fix
                }
            }
        }

        // 4. nothing can get further from the held point than it was on a flat rug,
        //    otherwise the rug stretches like rubber
        if let g = grabbed {
            let gi = g % nx, gj = g / nx
            let sx = width / Float(nx - 1), sy = height / Float(ny - 1)
            for i in pos.indices where i != g {
                let dx = Float(i % nx - gi) * sx, dy = Float(i / nx - gj) * sy
                let longest = (dx * dx + dy * dy).squareRoot() * 1.01
                let d = pos[i] - pos[g]
                let length = simd_length(d)
                if length > longest { pos[i] = pos[g] + d * (longest / length) }
            }
        }

        // 5. folded parts rest on each other instead of passing through
        collideWithItself()

        // 6. the floor and the screen edges
        for i in pos.indices {
            pos[i].x = max(0, min(pos[i].x, bounds.x))
            pos[i].y = max(0, min(pos[i].y, bounds.y))
            if pos[i].z <= 0 {
                pos[i].z = 0
                prev[i].z = 0
                prev[i].x += (pos[i].x - prev[i].x) * floorFriction
                prev[i].y += (pos[i].y - prev[i].y) * floorFriction
            }
        }
    }

    /// Points are sorted into small cells, so each one is compared only with its neighbours.
    private func collideWithItself() {
        for c in head.indices { head[c] = -1 }
        for i in pos.indices {
            let cx = max(0, min(Int(pos[i].x / thickness), gridColumns - 1))
            let cy = max(0, min(Int(pos[i].y / thickness), gridRows - 1))
            let cell = cy * gridColumns + cx
            next[i] = head[cell]
            head[cell] = i
        }
        let held = grabbed ?? -1
        for i in pos.indices {
            let cx = max(0, min(Int(pos[i].x / thickness), gridColumns - 1))
            let cy = max(0, min(Int(pos[i].y / thickness), gridRows - 1))
            for y in max(0, cy - 1)...min(gridRows - 1, cy + 1) {
                for x in max(0, cx - 1)...min(gridColumns - 1, cx + 1) {
                    var j = head[y * gridColumns + x]
                    while j >= 0 {
                        // skip near neighbours, the links already handle them
                        if j > i && (abs(i % nx - j % nx) > 2 || abs(i / nx - j / nx) > 2) {
                            let d = pos[i] - pos[j]
                            let length = simd_length(d)
                            if length < thickness && length > 0.0001 {
                                let push = d * ((thickness - length) / length * 0.25)
                                if i != held { pos[i] += push }
                                if j != held { pos[j] -= push }
                                // a little friction between layers
                                let slide = (pos[i] - prev[i]) - (pos[j] - prev[j])
                                prev[i] += slide * 0.05
                                prev[j] -= slide * 0.05
                            }
                        }
                        j = next[j]
                    }
                }
            }
        }
    }
}
