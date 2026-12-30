import * as T from 'three'

// Composite horizontal slices from the valley floor up. Depth testing lets
// each ridge break through the mist at its own elevation.
export function cloudBank() {
  // Bake periodic noise once so each slice only needs three texture reads.
  T.MathUtils.seededRandom(431)
  const size = 512
  const heights = new Float32Array(size * size)
  for (let cells = 8; cells <= 256; cells *= 2) {
    const grid = Float32Array.from({ length: cells ** 2 }, () =>
      T.MathUtils.seededRandom(),
    )
    const smooth = (t) => t * t * (3 - 2 * t)
    const sample = (x, y) => grid[(y % cells) * cells + (x % cells)]
    for (let i = 0; i < heights.length; i++) {
      const u = ((i % size) * cells) / size,
        v = (Math.floor(i / size) * cells) / size
      const x = Math.floor(u),
        y = Math.floor(v)
      const row = (j) =>
        T.MathUtils.lerp(sample(x, j), sample(x + 1, j), smooth(u - x))
      const n = T.MathUtils.lerp(row(y), row(y + 1), smooth(v - y))
      heights[i] += ((1 - Math.abs(2 * n - 1)) * 4) / cells
    }
  }
  const noise = new T.DataTexture(
    Uint8Array.from(heights, (h) => h * 255),
    size,
    size,
    T.RedFormat,
  )
  noise.wrapS = noise.wrapT = T.RepeatWrapping
  noise.minFilter = noise.magFilter = T.LinearFilter
  noise.needsUpdate = true
  const material = new T.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    fog: true,
    uniforms: {
      ...T.UniformsUtils.clone(T.UniformsLib.fog),
      field: { value: noise },
      time: { value: 0 },
    },
    vertexShader: `
      #include <fog_pars_vertex>
      varying vec3 layer;
      void main() {
        layer = position + vec3(0.,0.,float(gl_InstanceID) * .52 - 6.);
        vec4 mvPosition = modelViewMatrix * vec4(layer,1.);
        gl_Position = projectionMatrix * mvPosition;
        #include <fog_vertex>
      }`,
    fragmentShader: `
      #include <fog_pars_fragment>
      varying vec3 layer;
      uniform sampler2D field;
      uniform float time;
      uniform mat4 projectionMatrix;
      void main() {
        // Stagger samples along the viewing ray to soften the contour lines
        // where the horizontal slices meet a steep rock face.
        float jitter = fract(52.982 * fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))))-.5;
        vec3 ray = layer-cameraPosition;
        vec3 point = layer + ray * (.52*jitter/ray.z);
        vec4 clip = projectionMatrix * viewMatrix * vec4(point,1.);
        gl_FragDepth = .5 + .5*clip.z/clip.w;
        vec2 p = (point.xy - vec2(.21,.07)*time) / 108.;
        float curl = texture2D(field,p*2.3+time*.0009).r-.5;
        p += vec2(.044,-.032)*curl + point.z * vec2(.002,-.001);
        float height = texture2D(field,p).r * 12. - 7. + curl*1.65;
        float density = smoothstep(-1.3,2.,height-point.z);
        float shade = texture2D(field,p+vec2(-.016,.010)).r*12.-7.-point.z;
        float light = 1.-smoothstep(-.8,3.6,shade-curl);
        vec3 color = mix(vec3(.39,.49,.66),vec3(1.,.92,.79),light);
        color += .09 * smoothstep(-3.,3.,point.z);
        gl_FragColor = vec4(color,layer.z < -5.9 ? 1. : density*.34*smoothstep(23.,31.,length(point.xy)));
        #include <colorspace_fragment>
        #include <fog_fragment>
      }`,
  })
  const bank = new T.InstancedMesh(
    new T.RingGeometry(23, 280, 96),
    material,
    21,
  )
  bank.frustumCulled = false
  bank.renderOrder = -1
  return bank
}

// One cutout shared by the pine and scrub shoots. Let gaps between the
// needles survive minification without sorting thousands of transparent faces.
function sprigTexture() {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = 128
  const ctx = canvas.getContext('2d')
  ctx.translate(64, 126)
  ctx.fillStyle = '#fff'
  for (let i = -2; i <= 2; i++) {
    ctx.save()
    ctx.rotate(i * 0.42)
    const length = 107 - Math.abs(i) * 22
    ctx.fillRect(-2, -length, 4, length)
    for (let j = 0; j < 35; j++) {
      const t = j / 35
      ctx.save()
      ctx.translate(0, -length * t)
      ctx.rotate((j % 2 ? 1 : -1) * (0.25 + T.MathUtils.seededRandom() * 0.95))
      ctx.beginPath()
      ctx.ellipse(0, -11, 3, 12 + 5 * (1 - t), 0, 0, Math.PI * 2)
      ctx.fill()
      ctx.restore()
    }
    ctx.restore()
  }
  return new T.CanvasTexture(canvas)
}

export function foliage(geometry) {
  const { position, color } = geometry.attributes
  const faces = geometry.index.array
  const shoots = new T.InstancedMesh(
    new T.PlaneGeometry().translate(0, 0.32, 0),
    new T.MeshLambertMaterial({
      map: sprigTexture(),
      alphaTest: 0.35,
      side: T.DoubleSide,
    }),
    faces.length / 3,
  )
  const face = new T.Triangle(),
    item = new T.Object3D(),
    tint = new T.Color()
  const up = new T.Vector3(0, 1, 0),
    direction = new T.Vector3()
  const random = T.MathUtils.seededRandom
  let count = 0
  for (let i = 0; i < faces.length; i += 3) {
    tint.fromBufferAttribute(color, faces[i])
    if (tint.g < tint.r) continue // bark
    face.setFromAttributeAndIndices(
      position,
      faces[i],
      faces[i + 1],
      faces[i + 2],
    )
    face.getMidpoint(item.position)
    face.getNormal(direction)
    direction.z += 0.48
    item.quaternion.setFromUnitVectors(up, direction.normalize())
    item.rotateY(random() * Math.PI)
    const size =
      Math.min(0.42, Math.sqrt(face.getArea()) * 1.65) * (0.7 + random() * 0.6)
    item.scale.setScalar(size)
    item.updateMatrix()
    shoots.setMatrixAt(count, item.matrix)
    shoots.setColorAt(count++, tint.multiplyScalar(0.95 + random() * 0.85))
  }
  shoots.count = count
  shoots.receiveShadow = true
  return shoots
}
