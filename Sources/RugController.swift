import AppKit
import SceneKit

/// Receives the mouse and passes it on.
final class RugView: SCNView {
    weak var controller: RugController?

    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    private func point(_ e: NSEvent) -> SIMD2<Float> {
        let p = convert(e.locationInWindow, from: nil)
        return SIMD2<Float>(Float(p.x), Float(p.y))
    }

    override func mouseDown(with event: NSEvent) { controller?.grab(at: point(event)) }
    override func mouseDragged(with event: NSEvent) { controller?.drag(to: point(event)) }
    override func mouseUp(with event: NSEvent) { controller?.letGo() }
    override func scrollWheel(with event: NSEvent) { controller?.rotate(by: Float(event.scrollingDeltaY) * 0.004) }

    override func rightMouseDown(with event: NSEvent) {
        guard let menu = controller?.menuProvider?() else { return }
        NSMenu.popUpContextMenu(menu, with: event, for: self)
    }
}

/// Owns the transparent window, runs the simulation and draws the rug.
final class RugController {
    let screenSize: SIMD2<Float>
    var menuProvider: (() -> NSMenu)?

    private let window: NSPanel
    private let view: RugView
    private var cloth: Cloth
    private var bumps: Bumps
    private var iconSpots: [SIMD2<Float>] = []

    private let frontNode = SCNNode()
    private let backNode = SCNNode()
    private let shadowNode = SCNNode()
    private let front = SCNMaterial()
    private let back = SCNMaterial()
    private let shadow = SCNMaterial()

    private var indices: [Int32] = []
    private var uvs: [CGPoint] = []

    private var timer: Timer?
    private var awake = true
    private var calmFrames = 0
    private var framesSinceTouch = 0

    var isResting: Bool { !awake }
    var center: SIMD2<Float> { cloth.pose().center }

    init(screen: NSScreen) {
        let frame = screen.frame
        screenSize = SIMD2<Float>(Float(frame.width), Float(frame.height))
        cloth = Cloth(width: screenSize.x * 0.42, height: screenSize.x * 0.28, columns: 48, bounds: screenSize)
        bumps = Bumps(size: screenSize)

        // A see-through window just above the desktop icons and below every other window.
        window = NSPanel(contentRect: frame, styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        window.level = NSWindow.Level(rawValue: Int(CGWindowLevelForKey(.desktopIconWindow)) + 1)
        window.isOpaque = false
        window.backgroundColor = .clear
        window.hasShadow = false
        window.collectionBehavior = [.canJoinAllSpaces, .stationary, .ignoresCycle]
        window.ignoresMouseEvents = true
        window.hidesOnDeactivate = false
        window.isReleasedWhenClosed = false

        view = RugView(frame: NSRect(origin: .zero, size: frame.size), options: nil)
        view.controller = self
        setUpScene()
        window.contentView = view
        window.setFrame(frame, display: true)
        window.orderFrontRegardless()

        timer = Timer(timeInterval: 1.0 / 60, repeats: true) { [weak self] _ in self?.tick() }
        RunLoop.main.add(timer!, forMode: .common)
    }

    private func setUpScene() {
        let scene = SCNScene()
        view.scene = scene
        view.backgroundColor = .clear
        view.antialiasingMode = .multisampling4X

        // A camera looking straight down. One unit in the scene is one point on screen.
        let camera = SCNCamera()
        camera.usesOrthographicProjection = true
        camera.orthographicScale = Double(screenSize.y / 2)
        camera.zNear = 1
        camera.zFar = 4000
        let cameraNode = SCNNode()
        cameraNode.camera = camera
        cameraNode.position = vector(SIMD3<Float>(screenSize.x / 2, screenSize.y / 2, 2000))
        scene.rootNode.addChildNode(cameraNode)
        view.pointOfView = cameraNode

        let ambient = SCNNode()
        ambient.light = SCNLight()
        ambient.light?.type = .ambient
        ambient.light?.intensity = 450
        scene.rootNode.addChildNode(ambient)

        // light from the top left, so that bumps and folds get shading
        let sun = SCNNode()
        sun.light = SCNLight()
        sun.light?.type = .directional
        sun.light?.intensity = 750
        sun.position = vector(SIMD3<Float>(-1, 1, 1.2))
        sun.look(at: SCNVector3(x: 0, y: 0, z: 0))
        scene.rootNode.addChildNode(sun)

        // keep the fine pattern sharp and free of shimmer
        for material in [front, back] {
            material.diffuse.mipFilter = .linear
            material.diffuse.maxAnisotropy = 8
        }
        front.lightingModel = .lambert
        front.cullMode = .back
        back.lightingModel = .lambert
        back.cullMode = .front
        back.multiply.contents = NSColor(white: 0.6, alpha: 1)   // the underside is duller
        shadow.lightingModel = .constant
        shadow.diffuse.contents = NSColor.black
        shadow.transparency = 0.3
        shadow.isDoubleSided = true
        shadowNode.renderingOrder = 1

        scene.rootNode.addChildNode(frontNode)
        scene.rootNode.addChildNode(backNode)
        scene.rootNode.addChildNode(shadowNode)
    }

    // MARK: the rug

    /// Put a new picture on the rug. `aspect` is the picture's height divided by its width.
    func setPicture(_ contents: Any, aspect: Float) {
        front.diffuse.contents = contents
        back.diffuse.contents = contents

        var width = screenSize.x * 0.46
        var height = width * aspect
        let tallest = screenSize.y * 0.7
        if height > tallest {
            width *= tallest / height
            height = tallest
        }
        // about 48 points along the longer side
        let columns = aspect <= 1 ? 48 : max(12, Int(48 / aspect))
        cloth = Cloth(width: width, height: height, columns: columns, bounds: screenSize)
        buildTriangles()
        cloth.layout(center: screenSize * 0.5, angle: 0, drop: 80)
        wake()
    }

    func dropAgain() {
        let pose = cloth.pose()
        cloth.layout(center: pose.center, angle: pose.angle, drop: 100)
        wake()
    }

    func setBumps(_ centers: [SIMD2<Float>]) {
        if centers == iconSpots { return }
        iconSpots = centers
        bumps.setBumps(centers)
        draw()
    }

    private func buildTriangles() {
        indices = []
        uvs = []
        for j in 0..<cloth.ny {
            for i in 0..<cloth.nx {
                uvs.append(CGPoint(x: CGFloat(i) / CGFloat(cloth.nx - 1), y: 1 - CGFloat(j) / CGFloat(cloth.ny - 1)))
                if i + 1 < cloth.nx && j + 1 < cloth.ny {
                    let a = Int32(cloth.index(i, j)), b = Int32(cloth.index(i + 1, j))
                    let c = Int32(cloth.index(i + 1, j + 1)), d = Int32(cloth.index(i, j + 1))
                    indices += [a, b, c, a, c, d]
                }
            }
        }
    }

    // MARK: mouse

    func grab(at m: SIMD2<Float>) {
        guard let i = cloth.pick(m) else { return }
        cloth.grab(i, lift: 90)
        wake()
    }

    func drag(to m: SIMD2<Float>) {
        guard cloth.grabbed != nil else { return }
        cloth.grabTarget = SIMD3<Float>(m.x, m.y, cloth.grabTarget.z)
        wake()
    }

    func letGo() {
        cloth.letGo()
        wake()
    }

    func rotate(by angle: Float) {
        if angle == 0 { return }
        cloth.rotate(by: angle)
        wake()
    }

    /// Clicks go through to the desktop unless the mouse is over the rug.
    private func updateMouseThrough() {
        if cloth.grabbed != nil { return }
        let mouse = NSEvent.mouseLocation
        let m = SIMD2<Float>(Float(mouse.x - window.frame.minX), Float(mouse.y - window.frame.minY))
        // someone is dragging a file across the desktop: stay out of the way
        let otherDrag = NSEvent.pressedMouseButtons != 0 && window.ignoresMouseEvents
        let overRug = !otherDrag && cloth.pick(m) != nil
        if window.ignoresMouseEvents == overRug { window.ignoresMouseEvents = !overRug }
    }

    // MARK: every frame

    private func wake() {
        awake = true
        calmFrames = 0
        framesSinceTouch = 0
    }

    private func tick() {
        updateMouseThrough()
        guard awake else { return }

        cloth.step(dt: 1.0 / 60)
        draw()

        // stop simulating once nothing moves, to save the battery
        framesSinceTouch += 1
        calmFrames = cloth.movement < 0.25 ? calmFrames + 1 : 0
        if cloth.grabbed == nil && (calmFrames > 40 || framesSinceTouch > 360) { awake = false }
    }

    private func vector(_ p: SIMD3<Float>) -> SCNVector3 {
        SCNVector3(x: CGFloat(p.x), y: CGFloat(p.y), z: CGFloat(p.z))
    }

    private func draw() {
        // lift the rug where there is an icon underneath
        let p = cloth.pos.map { q -> SIMD3<Float> in
            let lift = bumps.height(at: SIMD2<Float>(q.x, q.y)) * max(0, 1 - q.z / 60)
            return SIMD3<Float>(q.x, q.y, q.z + lift)
        }
        var vertices: [SCNVector3] = []
        var up: [SCNVector3] = []
        var down: [SCNVector3] = []
        var flat: [SCNVector3] = []

        for j in 0..<cloth.ny {
            for i in 0..<cloth.nx {
                let q = p[cloth.index(i, j)]
                let across = p[cloth.index(min(i + 1, cloth.nx - 1), j)] - p[cloth.index(max(i - 1, 0), j)]
                let along = p[cloth.index(i, min(j + 1, cloth.ny - 1))] - p[cloth.index(i, max(j - 1, 0))]
                var n = simd_cross(across, along)
                let length = simd_length(n)
                n = length > 0 ? n / length : SIMD3<Float>(0, 0, 1)
                vertices.append(vector(q))
                up.append(vector(n))
                down.append(vector(-n))
                // the shadow is the rug squashed onto the floor, further away the higher it is
                flat.append(vector(SIMD3<Float>(q.x + 5 + q.z * 0.35, q.y - 5 - q.z * 0.35, -1)))
            }
        }

        let element = SCNGeometryElement(indices: indices, primitiveType: .triangles)
        let picture = SCNGeometrySource(textureCoordinates: uvs)

        func mesh(_ sources: [SCNGeometrySource], _ material: SCNMaterial) -> SCNGeometry {
            let g = SCNGeometry(sources: sources, elements: [element])
            g.materials = [material]
            return g
        }

        frontNode.geometry = mesh([SCNGeometrySource(vertices: vertices), SCNGeometrySource(normals: up), picture], front)
        backNode.geometry = mesh([SCNGeometrySource(vertices: vertices), SCNGeometrySource(normals: down), picture], back)
        shadowNode.geometry = mesh([SCNGeometrySource(vertices: flat)], shadow)
    }
}
