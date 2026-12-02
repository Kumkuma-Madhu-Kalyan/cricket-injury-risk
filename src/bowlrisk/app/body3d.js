// 3D body for the Bowling technique check (Streamlit component, v2).
// mode "motion": the uploaded video beside a 3D body that repeats the pose found in it, frame by frame.
// mode "heat":   a still 3D body whose regions are coloured by level.
// The body is built from smooth rounded parts and lit like a clay figure; a coloured skeleton is drawn over it.
// Three.js (MIT) is loaded from app/static/three.module.min.js, so nothing is fetched from the internet.

const instances = new WeakMap()
const templates = new WeakMap()       // the untouched markup of each mounted component, so a re-run starts from a clean page

export default function (component) {
  const { data, parentElement } = component
  const prev = instances.get(parentElement)
  if (prev && prev.sig === data.sig) return prev.cleanup          // same content: do not restart playback
  if (prev) prev.cleanup()
  const stage0 = parentElement.querySelector(".stage")
  if (stage0 && !templates.has(parentElement)) templates.set(parentElement, stage0.cloneNode(true))
  else if (stage0) stage0.replaceWith(templates.get(parentElement).cloneNode(true))
  const inst = { sig: data.sig, dead: false, dispose: null }
  inst.cleanup = () => { inst.dead = true; if (inst.dispose) inst.dispose(); instances.delete(parentElement) }
  instances.set(parentElement, inst)
  start(parentElement, data, inst).catch((err) => {
    const box = parentElement.querySelector(".err")
    if (box) { box.hidden = false; box.textContent = "The 3D view could not start: " + (err && err.message ? err.message : err) }
  })
  return inst.cleanup
}

const LEVEL_COLOUR = { low: "#43a047", moderate: "#f9a825", high: "#e53935" }
const LEVEL_STRENGTH = { low: 0.55, moderate: 0.85, high: 1.0 }
const LEVEL_WORD = { low: "low", moderate: "moderate", high: "high" }
const GREY = "#dfe3e8"

// the still figure: a right-arm bowler in the delivery stride, seen from behind (metres, viewer axes: x right, y up, z toward the
// viewer, so the bowler faces -z like the bowler in a back-view video). Written by hand as a generic pose, not taken from any bowler.
// For a left-arm bowler the figure is mirrored (see mirrorPose).
const STATIC_POSE = {
  nose: [0, 1.60, -0.10], left_ear: [-0.075, 1.63, 0], right_ear: [0.075, 1.63, 0],
  left_shoulder: [-0.19, 1.43, -0.04], right_shoulder: [0.19, 1.40, 0.05],
  left_elbow: [-0.27, 1.71, -0.12], right_elbow: [0.29, 1.14, 0.16],
  left_wrist: [-0.22, 1.95, -0.16], right_wrist: [0.30, 0.90, 0.26],
  left_index: [-0.21, 2.03, -0.18], right_index: [0.30, 0.82, 0.29],
  left_hip: [-0.10, 0.92, -0.02], right_hip: [0.10, 0.92, 0.02],
  left_knee: [-0.12, 0.56, -0.30], right_knee: [0.12, 0.50, 0.10],
  left_ankle: [-0.14, 0.10, -0.50], right_ankle: [0.13, 0.09, 0.20],
  left_heel: [-0.14, 0.04, -0.45], right_heel: [0.13, 0.04, 0.24],
  left_foot_index: [-0.14, 0.03, -0.63], right_foot_index: [0.13, 0.03, 0.06],
}

// where each region's colour sits on the body: a short line between named points (t = 0 at the first, 1 at the second)
const mirrorName = (n) => (n.startsWith("left_") ? "right_" + n.slice(5) : n.startsWith("right_") ? "left_" + n.slice(6) : n)

const REGION_FOCUS = {
  lower_back: { a: "mid_hip", b: "mid_shoulder", t0: 0.0, t1: 0.5, radius: 0.17 },
}

async function start(root, data, inst) {
  const THREE = await import(new URL(data.three_url, window.location.href).href)
  if (inst.dead) return
  const mode = data.mode
  const motion = data.motion || null
  const hand = data.hand || "right"
  const H = motion ? motion.height : 1.75
  const s = H / 1.75                                          // body scale: every size below is for a 1.75 m person
  const $ = (q) => root.querySelector(q)
  const glBox = $(".gl")
  const stage = $(".stage")

  // ---- renderer, scene, camera --------------------------------------------------------------------------------
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: false })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
  renderer.outputColorSpace = THREE.SRGBColorSpace
  glBox.appendChild(renderer.domElement)
  const scene = new THREE.Scene()
  const camera = new THREE.PerspectiveCamera(32, 1, 0.05, 50)
  scene.add(new THREE.HemisphereLight(0xffffff, 0x9aa3b0, 1.25))
  const key = new THREE.DirectionalLight(0xffffff, 1.7); key.position.set(2.2, 3.2, 3.0); scene.add(key)
  const rim = new THREE.DirectionalLight(0xdfe8ff, 0.8); rim.position.set(-2.5, 2.0, -2.5); scene.add(rim)

  // soft ground shadow
  {
    const c = document.createElement("canvas"); c.width = c.height = 128
    const g = c.getContext("2d"); const gr = g.createRadialGradient(64, 64, 4, 64, 64, 62)
    gr.addColorStop(0, "rgba(40,50,65,0.38)"); gr.addColorStop(1, "rgba(40,50,65,0)")
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128)
    const tex = new THREE.CanvasTexture(c)
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(1.6 * s, 1.6 * s),
      new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false }))
    floor.rotation.x = -Math.PI / 2; floor.position.y = 0.002; scene.add(floor)
  }

  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z)

  // ---- the body -----------------------------------------------------------------------------------------------
  const grey = new THREE.Color(GREY)
  const bodyMat = new THREE.MeshStandardMaterial({ color: 0xffffff, vertexColors: true, roughness: 0.62, metalness: 0.0 })
  const bodyMeshes = []
  function paint(geom) {
    const n = geom.attributes.position.count
    const a = new Float32Array(n * 3)
    for (let i = 0; i < n; i++) { a[3 * i] = grey.r; a[3 * i + 1] = grey.g; a[3 * i + 2] = grey.b }
    geom.setAttribute("color", new THREE.BufferAttribute(a, 3))
    return geom
  }
  function addMesh(geom) {
    const m = new THREE.Mesh(paint(geom), bodyMat); m.matrixAutoUpdate = true
    scene.add(m); bodyMeshes.push(m); return m
  }
  const tube = (rA, rB) => addMesh(new THREE.CylinderGeometry(rB * s, rA * s, 1, 28, 1))     // radius rA at the first point
  const ball = (r) => addMesh(new THREE.SphereGeometry(r * s, 32, 24))
  const blob = () => addMesh(new THREE.SphereGeometry(1, 40, 28))                             // unit sphere, scaled to an ellipsoid

  const parts = {
    upperArm: [tube(0.056, 0.044), tube(0.056, 0.044)], foreArm: [tube(0.044, 0.032), tube(0.044, 0.032)],
    hand: [tube(0.032, 0.018), tube(0.032, 0.018)],
    thigh: [tube(0.092, 0.062), tube(0.092, 0.062)], shin: [tube(0.062, 0.042), tube(0.062, 0.042)],
    foot: [tube(0.042, 0.028), tube(0.042, 0.028)],
    shoulderBall: [ball(0.064), ball(0.064)], elbowBall: [ball(0.044), ball(0.044)], wristBall: [ball(0.032), ball(0.032)],
    hipBall: [ball(0.094), ball(0.094)], kneeBall: [ball(0.062), ball(0.062)], ankleBall: [ball(0.044), ball(0.044)],
    heelBall: [ball(0.040), ball(0.040)],
    neck: tube(0.056, 0.048), head: blob(),
  }


  // the torso is one smooth lofted shape: rings of ellipses from the pelvis to the base of the neck, re-shaped every frame
  const RINGS = 22, SEG = 40, T0 = -0.10, T1 = 1.10
  const torsoMat = bodyMat.clone(); torsoMat.side = THREE.DoubleSide
  const torsoGeom = new THREE.BufferGeometry()
  const tpos = new Float32Array((RINGS * SEG + 2) * 3)
  torsoGeom.setAttribute("position", new THREE.BufferAttribute(tpos, 3))
  {
    const idx = []
    for (let r = 0; r < RINGS - 1; r++) for (let k = 0; k < SEG; k++) {
      const a = r * SEG + k, b = r * SEG + (k + 1) % SEG, c = (r + 1) * SEG + k, d = (r + 1) * SEG + (k + 1) % SEG
      idx.push(a, c, b, b, c, d)
    }
    const bot = RINGS * SEG, top = RINGS * SEG + 1
    for (let k = 0; k < SEG; k++) { idx.push(bot, k, (k + 1) % SEG); idx.push(top, (RINGS - 1) * SEG + (k + 1) % SEG, (RINGS - 1) * SEG + k) }
    torsoGeom.setIndex(idx)
  }
  const torso = new THREE.Mesh(paint(torsoGeom), torsoMat); torso.frustumCulled = false
  scene.add(torso); bodyMeshes.push(torso)
  const smooth01 = (x) => x * x * (3 - 2 * x)
  function profile(t, sw, hw) {          // half-width and half-depth of the torso at height t (0 = hip line, 1 = shoulder line)
    const hh = hw / 2
    const tab = [[-0.10, hh + 0.060 * s, 0.085 * s], [0.0, hh + 0.088 * s, 0.108 * s], [0.14, hh + 0.066 * s, 0.100 * s],
      [0.32, sw * 0.37, 0.090 * s], [0.56, sw * 0.44, 0.106 * s], [0.80, sw * 0.50 + 0.012 * s, 0.116 * s],
      [0.95, sw * 0.46 + 0.012 * s, 0.092 * s], [1.05, sw * 0.26, 0.064 * s], [1.10, 0.055 * s, 0.050 * s]]
    for (let i = 0; i < tab.length - 1; i++) if (t <= tab[i + 1][0]) {
      const u = smooth01(Math.max(0, (t - tab[i][0]) / (tab[i + 1][0] - tab[i][0])))
      return [tab[i][1] + (tab[i + 1][1] - tab[i][1]) * u, tab[i][2] + (tab[i + 1][2] - tab[i][2]) * u]
    }
    const e = tab[tab.length - 1]; return [e[1], e[2]]
  }
  const tx = V(), ty = V(), tz = V(), tc = V()
  function shapeTorso(sw, hw, hipAcross, shAcross, spine) {
    ty.copy(spine).normalize()
    for (let r = 0; r < RINGS; r++) {
      const t = T0 + (T1 - T0) * r / (RINGS - 1)
      const [aw, ad] = profile(t, sw, hw)
      tx.copy(hipAcross).lerp(shAcross, smooth01(Math.max(0, Math.min(1, t)))).normalize()   // the ring turns from the hips to the shoulders
      tz.crossVectors(tx, ty).normalize(); tx.crossVectors(ty, tz).normalize()
      tc.copy(P.mid_hip).addScaledVector(spine, t)
      for (let k = 0; k < SEG; k++) {
        const th = (6.283185307 * k) / SEG, c = Math.cos(th), sn = Math.sin(th)
        const o = (r * SEG + k) * 3
        tpos[o] = tc.x + tx.x * aw * c + tz.x * ad * sn
        tpos[o + 1] = tc.y + tx.y * aw * c + tz.y * ad * sn
        tpos[o + 2] = tc.z + tx.z * aw * c + tz.z * ad * sn
      }
    }
    const bo = RINGS * SEG * 3, c0 = P.mid_hip, c1 = tc
    tpos[bo] = P.mid_hip.x + spine.x * (T0 - 0.02); tpos[bo + 1] = P.mid_hip.y + spine.y * (T0 - 0.02); tpos[bo + 2] = P.mid_hip.z + spine.z * (T0 - 0.02)
    tpos[bo + 3] = c1.x; tpos[bo + 4] = c1.y; tpos[bo + 5] = c1.z
    torsoGeom.attributes.position.needsUpdate = true
    torsoGeom.computeVertexNormals()
  }

  // skeleton overlay (drawn on top of the body, like the picture): coloured bones and white joint circles
  const BONE = { spine: 0x2f7cf6, arm: 0x2fb344, bowl: 0xf08a24, leg: 0xf5c518 }
  const bones = []
  function bone(a, b, colour) {
    const m = new THREE.Mesh(new THREE.CylinderGeometry(0.0125 * s, 0.0125 * s, 1, 10, 1),
      new THREE.MeshBasicMaterial({ color: colour, depthTest: false, transparent: true }))
    m.renderOrder = 10; scene.add(m); bones.push({ m, a, b }); return m
  }
  const ringTex = (() => {
    const c = document.createElement("canvas"); c.width = c.height = 64
    const g = c.getContext("2d")
    g.beginPath(); g.arc(32, 32, 24, 0, 6.2832); g.fillStyle = "#ffffff"; g.fill()
    g.lineWidth = 6; g.strokeStyle = "#3a4452"; g.stroke()
    return new THREE.CanvasTexture(c)
  })()
  const dots = []
  function dot(name) {
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: ringTex, depthTest: false, transparent: true }))
    sp.scale.set(0.05 * s, 0.05 * s, 1); sp.renderOrder = 11; scene.add(sp); dots.push({ sp, name }); return sp
  }
  const bowlSide = hand === "left" ? "left" : "right", otherSide = bowlSide === "left" ? "right" : "left"
  const armColour = (side) => (side === bowlSide ? BONE.bowl : BONE.arm)
  for (const side of ["left", "right"]) {
    bone(`${side}_shoulder`, `${side}_elbow`, armColour(side)); bone(`${side}_elbow`, `${side}_wrist`, armColour(side))
    bone(`${side}_hip`, `${side}_knee`, BONE.leg); bone(`${side}_knee`, `${side}_ankle`, BONE.leg)
    bone(`${side}_ankle`, `${side}_foot_index`, BONE.leg); bone(`${side}_ankle`, `${side}_heel`, BONE.leg)
  }
  bone("mid_shoulder", "mid_hip", BONE.spine); bone("left_shoulder", "right_shoulder", BONE.spine)
  bone("left_hip", "right_hip", BONE.spine); bone("mid_shoulder", "head", BONE.spine)
  for (const n of ["head", "left_shoulder", "right_shoulder", "left_elbow", "right_elbow", "left_wrist", "right_wrist", "left_hip",
    "right_hip", "left_knee", "right_knee", "left_ankle", "right_ankle", "left_foot_index", "right_foot_index", "mid_hip", "mid_shoulder"]) dot(n)

  // ---- pose -> body ---------------------------------------------------------------------------------------------
  const P = {}                                                          // joint name -> Vector3 (reused every frame)
  for (const n of Object.keys(STATIC_POSE)) P[n] = V()
  for (const n of ["mid_shoulder", "mid_hip", "head"]) P[n] = V()
  const UP = V(0, 1, 0)
  const tmpA = V(), tmpB = V(), tmpC = V(), tmpD = V()
  const basis = new THREE.Matrix4()

  function limb(mesh, a, b) {
    tmpA.copy(b).sub(a); const len = Math.max(tmpA.length(), 1e-4)
    mesh.position.copy(a).add(b).multiplyScalar(0.5)
    mesh.quaternion.setFromUnitVectors(UP, tmpA.multiplyScalar(1 / len)); mesh.scale.set(1, len, 1)
  }
  function ellipsoid(mesh, centre, xAxis, yAxis, sx, sy, sz) {            // oriented from two axes; z = x cross y
    tmpB.copy(xAxis).normalize(); tmpC.crossVectors(tmpB, yAxis).normalize(); tmpD.crossVectors(tmpC, tmpB).normalize()
    basis.makeBasis(tmpB, tmpD, tmpC); mesh.quaternion.setFromRotationMatrix(basis)
    mesh.position.copy(centre); mesh.scale.set(sx, sy, sz)
  }
  const side2 = ["left", "right"]
  function poseBody() {                                                  // P (joint positions) -> every mesh and bone
    P.mid_shoulder.copy(P.left_shoulder).add(P.right_shoulder).multiplyScalar(0.5)
    P.mid_hip.copy(P.left_hip).add(P.right_hip).multiplyScalar(0.5)
    P.head.copy(P.left_ear).add(P.right_ear).multiplyScalar(0.5)
    const sw = P.left_shoulder.distanceTo(P.right_shoulder), hw = P.left_hip.distanceTo(P.right_hip)
    const upAxis = V().copy(P.mid_shoulder).sub(P.mid_hip)
    const ctr = V()
    shapeTorso(sw, hw, V().copy(P.right_hip).sub(P.left_hip), V().copy(P.right_shoulder).sub(P.left_shoulder), upAxis)
    const headUp = V().copy(P.head).sub(P.mid_shoulder)
    ellipsoid(parts.head, V().copy(P.head).addScaledVector(headUp.clone().normalize(), 0.012 * s), V().copy(P.right_ear).sub(P.left_ear), headUp,
      0.088 * s, 0.114 * s, 0.104 * s)
    limb(parts.neck, P.mid_shoulder, ctr.copy(P.head).addScaledVector(headUp.clone().normalize(), -0.03 * s))
    side2.forEach((sd, i) => {
      limb(parts.upperArm[i], P[`${sd}_shoulder`], P[`${sd}_elbow`]); limb(parts.foreArm[i], P[`${sd}_elbow`], P[`${sd}_wrist`])
      limb(parts.hand[i], P[`${sd}_wrist`], P[`${sd}_index`])
      limb(parts.thigh[i], P[`${sd}_hip`], P[`${sd}_knee`]); limb(parts.shin[i], P[`${sd}_knee`], P[`${sd}_ankle`])
      limb(parts.foot[i], P[`${sd}_ankle`], P[`${sd}_foot_index`])
      parts.shoulderBall[i].position.copy(P[`${sd}_shoulder`]); parts.elbowBall[i].position.copy(P[`${sd}_elbow`])
      parts.wristBall[i].position.copy(P[`${sd}_wrist`]); parts.hipBall[i].position.copy(P[`${sd}_hip`])
      parts.kneeBall[i].position.copy(P[`${sd}_knee`]); parts.ankleBall[i].position.copy(P[`${sd}_ankle`])
      parts.heelBall[i].position.copy(P[`${sd}_heel`])
    })
    for (const b of bones) limb(b.m, P[b.a], P[b.b])
    for (const d of dots) d.sp.position.copy(P[d.name])
    bodyMeshes.forEach((m) => m.updateMatrix())
  }

  // ---- heat colours ---------------------------------------------------------------------------------------------
  const regions = data.regions || []
  const heatColours = new Map()        // mesh -> Float32Array of tinted colours (computed once for the pose it was made in)
  const greyColours = new Map()
  function resolve(name) {             // regions.yaml says front_* / back_*: the front leg is opposite the bowling arm
    if (P[name]) return P[name]
    const m = /^(front|back)_(.*)$/.exec(name)
    if (m) return P[`${m[1] === "front" ? otherSide : bowlSide}_${m[2] === "foot" ? "foot_index" : m[2]}`] || null
    return null
  }
  function segDist(p, a, b) {
    tmpA.copy(b).sub(a); const l2 = tmpA.lengthSq()
    const t = l2 < 1e-9 ? 0 : Math.max(0, Math.min(1, tmpB.copy(p).sub(a).dot(tmpA) / l2))
    return tmpC.copy(a).addScaledVector(tmpA, t).distanceTo(p)
  }
  function regionLines(r) {            // a list of [from, to, radius] segments in the current pose
    const f = REGION_FOCUS[r.id]
    if (f) {
      const a = resolve(f.a), b = resolve(f.b); if (!a || !b) return []
      return [[V().copy(a).lerp(b, f.t0), V().copy(a).lerp(b, f.t1), f.radius * s]]
    }
    const pts = (r.joints || []).map(resolve).filter(Boolean)
    const out = []
    for (let i = 0; i + 1 < pts.length; i++) out.push([pts[i], pts[i + 1], 0.11 * s])
    return out
  }
  function buildHeat() {               // tint every body vertex by its distance to each region's line, using the current pose
    bodyMeshes.forEach((m) => m.updateMatrixWorld(true))
    const lines = regions.filter((r) => LEVEL_COLOUR[r.level]).map((r) => ({ tint: new THREE.Color(LEVEL_COLOUR[r.level]),
      k: LEVEL_STRENGTH[r.level], segs: regionLines(r) }))
    const v = V(), col = new THREE.Color()
    for (const m of bodyMeshes) {
      const pos = m.geometry.attributes.position, n = pos.count
      const arr = new Float32Array(n * 3), base = new Float32Array(n * 3)
      for (let i = 0; i < n; i++) {
        v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld)
        col.copy(grey); base[3 * i] = grey.r; base[3 * i + 1] = grey.g; base[3 * i + 2] = grey.b
        for (const L of lines) {
          let w = 0
          for (const [a, b, R] of L.segs) {
            const d = segDist(v, a, b)
            const x = Math.max(0, Math.min(1, (d - 0.45 * R) / (0.55 * R)))
            w = Math.max(w, 1 - x * x * (3 - 2 * x))                     // 1 at the core, fading to 0 at the radius
          }
          if (w > 0) col.lerp(L.tint, w * L.k)
        }
        arr[3 * i] = col.r; arr[3 * i + 1] = col.g; arr[3 * i + 2] = col.b
      }
      heatColours.set(m, arr); greyColours.set(m, base)
    }
  }
  function showHeat(on) {
    for (const m of bodyMeshes) {
      const src = on ? heatColours.get(m) : greyColours.get(m)
      if (!src) continue
      m.geometry.attributes.color.array.set(src); m.geometry.attributes.color.needsUpdate = true
    }
  }

  // ---- camera control: drag to turn, buttons for fixed views -----------------------------------------------------
  const cam = mode === "heat" ? { az: -0.95, el: 0.10, dist: 5.0 * s, target: V(0, 1.0 * s, 0) }
    : { az: 0.45, el: 0.12, dist: 4.1 * s, target: V(0, 0.88 * s, 0) }
  function placeCamera() {
    const d = cam.dist * Math.max(1, 0.8 / camera.aspect)        // a narrow pane: stand further back so a bent body still fits
    camera.position.set(cam.target.x + d * Math.sin(cam.az) * Math.cos(cam.el), cam.target.y + d * Math.sin(cam.el),
      cam.target.z + d * Math.cos(cam.az) * Math.cos(cam.el))
    camera.lookAt(cam.target)
  }
  let drag = null
  const el = renderer.domElement
  el.style.touchAction = "none"; el.style.cursor = "grab"
  const down = (e) => { drag = { x: e.clientX, y: e.clientY, az: cam.az, el: cam.el }; el.setPointerCapture(e.pointerId); el.style.cursor = "grabbing" }
  const move = (e) => {
    if (!drag) return
    cam.az = drag.az - (e.clientX - drag.x) * 0.008
    cam.el = Math.max(-0.2, Math.min(1.2, drag.el + (e.clientY - drag.y) * 0.006))
  }
  const up = () => { drag = null; el.style.cursor = "grab" }
  el.addEventListener("pointerdown", down); el.addEventListener("pointermove", move)
  el.addEventListener("pointerup", up); el.addEventListener("pointercancel", up)
  root.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => {
    const v = b.dataset.view
    cam.az = v === "back" ? 0.0 : v === "side" ? Math.PI / 2 : v === "front" ? Math.PI : 0.45; cam.el = 0.12
  }))
  const zoomBtn = (sel, f) => { const b = $(sel); if (b) b.addEventListener("click", () => { cam.dist = Math.max(1.6 * s, Math.min(8 * s, cam.dist * f)) }) }
  zoomBtn(".zin", 0.85); zoomBtn(".zout", 1 / 0.85)

  // ---- size -------------------------------------------------------------------------------------------------------
  function resize() {
    const w = glBox.clientWidth || 400, h = glBox.clientHeight || 500
    renderer.setSize(w, h, false); renderer.domElement.style.width = "100%"; renderer.domElement.style.height = "100%"
    camera.aspect = w / h; camera.updateProjectionMatrix()
  }
  const ro = new ResizeObserver(resize); ro.observe(glBox); resize()

  // ---- region labels (heat mode) -----------------------------------------------------------------------------------
  const labelLayer = $(".labels"); const labelEls = []
  const anchors = []
  if (labelLayer && mode === "heat") {
    for (const r of regions) {
      const e = document.createElement("div"); e.className = "lab"
      const word = LEVEL_WORD[r.level] || "not assessed"
      e.innerHTML = `<i style="background:${LEVEL_COLOUR[r.level] || "#9aa3ad"}"></i><span><b>${r.label}</b>: ${word}</span>`
      labelLayer.appendChild(e); labelEls.push(e)
    }
  }
  function updateLabels() {
    if (!labelEls.length) return
    const w = glBox.clientWidth, h = glBox.clientHeight
    regions.forEach((r, i) => {
      const segs = regionLines(r); if (!segs.length) { labelEls[i].style.display = "none"; return }
      const a = segs[0][0], b = segs[segs.length - 1][1]
      const p = V().copy(a).lerp(b, 0.5).project(camera)
      const e = labelEls[i]; e.style.display = ""
      // labels sit at the side of the figure, joined to the region by a short line (drawn with a border)
      const onLeft = r.id === "front_leg" ? (hand === "right") : false
      e.style.top = `${(1 - (p.y * 0.5 + 0.5)) * h - 12}px`
      if (onLeft) { e.style.left = "10px"; e.style.right = "auto" } else { e.style.right = "10px"; e.style.left = "auto" }
    })
  }

  // ---- playback ---------------------------------------------------------------------------------------------------
  let raf = 0, last = -1
  const note = $(".note")
  const placeholder = $(".nobody")

  function setFrame(p) {               // p = time * fps (fractional): blend the two neighbouring frames
    const n = motion.n
    const i0 = Math.max(0, Math.min(n - 1, Math.floor(p))), i1 = Math.min(n - 1, i0 + 1), a = Math.max(0, Math.min(1, p - i0))
    const ok0 = motion.valid[i0], ok1 = motion.valid[i1]
    const show = ok0 || ok1
    bodyMeshes.forEach((m) => { m.visible = show })
    bones.forEach((b) => { b.m.visible = show && skel.checked }); dots.forEach((d) => { d.sp.visible = show && skel.checked })
    if (placeholder) placeholder.hidden = show
    if (!show) return
    const f0 = motion.frames[ok0 ? i0 : i1], f1 = motion.frames[ok1 ? i1 : i0]
    const names = motion.joints
    for (let j = 0; j < names.length; j++) {
      P[names[j]].set(f0[3 * j] + (f1[3 * j] - f0[3 * j]) * a, f0[3 * j + 1] + (f1[3 * j + 1] - f0[3 * j + 1]) * a,
        f0[3 * j + 2] + (f1[3 * j + 2] - f0[3 * j + 2]) * a)
    }
    poseBody()
    if (note) {
      const f = Math.round(p); let msg = ""
      motion.events.forEach((ev) => {
        for (const [k, w] of [["bfc", "back foot lands"], ["ffc", "front foot lands"], ["release", "ball release"]]) {
          if (ev[k] != null && Math.abs(ev[k] - p) <= 1.5) msg = `Delivery ${ev.n}: ${w}`
        }
      })
      note.textContent = msg
    }
  }

  const skel = $(".skel"), heatBox = $(".heatbox")
  const showSkeleton = () => { bones.forEach((b) => { b.m.visible = skel.checked }); dots.forEach((d) => { d.sp.visible = skel.checked }) }
  if (skel) skel.addEventListener("change", () => { last = -1; if (mode === "heat") showSkeleton() })

  let video = $("video"), clock = null
  if (mode === "motion") {
    const vbar = $(".vbar")
    const speeds = root.querySelectorAll("[data-speed]")
    const fallback = () => {           // no video available: the 3D body plays on its own clock
      if (clock) return
      clock = { t: 0, playing: false, t0: 0 }
      const bar = $(".fallback"); bar.hidden = false
      const slider = bar.querySelector("input"), btn = bar.querySelector("button")
      slider.max = String(motion.n - 1)
      btn.onclick = () => { clock.playing = !clock.playing; clock.t0 = performance.now() - (slider.value / motion.fps) * 1000; btn.textContent = clock.playing ? "Pause" : "Play" }
      slider.oninput = () => { clock.playing = false; btn.textContent = "Play"; clock.t = Number(slider.value) / motion.fps }
      clock.slider = slider
    }
    if (data.video_url) {
      video.src = data.video_url
      video.addEventListener("error", () => { $(".verr").hidden = false; video.hidden = true; fallback() })
    } else { video.hidden = true; fallback() }
    speeds.forEach((b) => b.addEventListener("click", () => {
      video.playbackRate = Number(b.dataset.speed); speeds.forEach((x) => x.classList.toggle("on", x === b))
    }))
    const sel = $(".deliv")
    motion.events.forEach((ev, i) => { const o = document.createElement("option"); o.value = String(i); o.textContent = `Delivery ${ev.n}`; sel.appendChild(o) })
    root.querySelectorAll("[data-jump]").forEach((b) => b.addEventListener("click", () => {
      const ev = motion.events[Number(sel.value)]; if (!ev || ev[b.dataset.jump] == null) return
      const t = ev[b.dataset.jump] / motion.fps
      if (clock) { clock.t = t; clock.playing = false } else { video.pause(); video.currentTime = t }
    }))
    if (!motion.events.length) { sel.parentElement.hidden = true }
  }

  // for the heat view and the heat toggle: build the colours once, in the first pose that is drawn
  let heatReady = false
  function ensureHeat() { if (!heatReady && regions.length) { buildHeat(); heatReady = true } }

  if (mode === "heat") {
    for (const n of Object.keys(STATIC_POSE)) {
      const src = hand === "left" ? mirrorName(n) : n                 // left-arm bowler: the same pose with the sides swapped
      const [x, y, z] = STATIC_POSE[src].map((c) => c * s)
      P[n].set(hand === "left" ? -x : x, y, z)
    }
    poseBody(); ensureHeat(); showHeat(true); showSkeleton()
  } else if (heatBox) {
    if (!regions.length) heatBox.parentElement.hidden = true
    heatBox.addEventListener("change", () => { ensureHeat(); showHeat(heatBox.checked) })
  }

  function tick() {
    raf = requestAnimationFrame(tick)
    placeCamera()
    if (mode === "motion") {
      let t
      if (clock) {
        if (clock.playing) { clock.t = (performance.now() - clock.t0) / 1000; if (clock.t * motion.fps >= motion.n - 1) { clock.t = 0; clock.t0 = performance.now() } }
        t = clock.t; if (clock.slider) clock.slider.value = String(Math.round(t * motion.fps))
      } else t = video.currentTime
      const p = t * motion.fps
      if (p !== last || drag) { setFrame(p); if (heatBox && heatBox.checked) ensureHeat() }
      last = p
    }
    updateLabels()
    renderer.render(scene, camera)
  }
  tick()

  inst.dispose = () => {
    cancelAnimationFrame(raf); ro.disconnect()
    if (video) { video.pause(); video.removeAttribute("src"); video.load() }
    bodyMeshes.forEach((m) => m.geometry.dispose()); bodyMat.dispose()
    renderer.dispose(); if (renderer.domElement.parentNode) renderer.domElement.parentNode.removeChild(renderer.domElement)
    labelEls.forEach((e) => e.remove())
  }
}
