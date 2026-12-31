import * as T from 'three'

export const keys = 'a7 a8 b8 c8 d8 e8 a2 a1 b1 c1 f1 d1 e1'.split(' ')
export const names =
  'Cyclops Minotaur Hellhound Harpy Gaia Kronos Centaur Onager Pegasus Hazel Nico Annabeth Percy'.split(
    ' ',
  )
export const roles =
  'Pawn Rook Knight Bishop Queen King Pawn Rook Knight Bishop Bishop Queen King'.split(
    ' ',
  )
const palette = {
  'Aleppo pine 0': 0x304931,
  'Aleppo pine 1': 0x526c39,
  'Aleppo pine 2': 0x84934c,
  'Twisted trunks': 0x5c412d,
  Schist: 0x90867e,
  'Deep fissures': 0x534942,
  'Weathered ashlar': 0xc4ad95,
  'Honey limestone': 0xe4cbab,
  'Sunlit marble': 0xffefd6,
  'Midnight porphyry': 0x535665,
  Underworld: 0x160f12,
  Incisions: 0x432d21,
  'Antique bronze': 0xa96725,
  Electrum: 0xffbb49,
  'Pale gold': 0xe6a542,
  'Antique electrum': 0xc78632,
  'Champagne pearl': 0xffe1ac,
  Alabaster: 0xfff6e2,
  'Smoky quartz': 0xff7711,
  'Obsidian • Polished': 0x11121a,
  'Obsidian • Carved': 0x1b1b24,
  'Obsidian • Relief': 0x24232e,
  Jet: 0x141018,
  Recess: 0x080608,
}
// Keep the sculptor's finish separate from the pigment. Zero leaves the
// alabaster, inlays and deep recesses on the original lighting model.
const polish = {
  'Obsidian • Polished': 255,
  'Obsidian • Carved': 130,
  'Obsidian • Relief': 185,
}

// Gzipped indexed mesh. Each vertex stores three unsigned shorts, a signed
// normal and a palette index. Decode once, sharing geometry across the army.
export async function model(key) {
  const r = await fetch('./models/' + key + '.bin')
  if (!r.ok) throw Error(key)
  const buffer = await new Response(
    r.body.pipeThrough(new DecompressionStream('gzip')),
  ).arrayBuffer()
  const bytes = new Uint8Array(buffer),
    start = bytes.indexOf(10) + 1
  const [lo, scale, count, materials] = JSON.parse(
    new TextDecoder().decode(bytes.subarray(0, start)),
  )
  const colors = materials.map((m) => new T.Color(palette[m] ?? 0xffffff))
  const finishes = materials.map((m) => polish[m] ?? 0)
  const finish =
    keys.includes(key) || key.startsWith('portrait')
      ? new Uint8Array(count)
      : null
  const data = new DataView(buffer),
    pos = new Float32Array(count * 3),
    normal = new Int8Array(count * 3),
    color = new Uint8Array(count * 3)
  for (let i = 0; i < count; i++) {
    const offset = start + i * 10,
      material = bytes[offset + 9],
      c = colors[material]
    if (finish) finish[i] = finishes[material]
    for (let k = 0; k < 3; k++) {
      pos[i * 3 + k] = lo[k] + scale[k] * data.getUint16(offset + k * 2, true)
      normal[i * 3 + k] = data.getInt8(offset + 6 + k)
      color[i * 3 + k] = Math.round(255 * c['rgb'[k]])
    }
  }
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.BufferAttribute(pos, 3))
  g.setAttribute('normal', new T.BufferAttribute(normal, 3, true))
  g.setAttribute('color', new T.BufferAttribute(color, 3, true))
  if (finish) g.setAttribute('polish', new T.BufferAttribute(finish, 1, true))
  const Index = count > 65535 ? Uint32Array : Uint16Array
  g.setIndex(
    new T.BufferAttribute(new Index(buffer.slice(start + 10 * count)), 1),
  )
  g.computeBoundingBox()
  return g
}
export function stone(texture, figure = false) {
  const mat = new T.MeshPhongMaterial({
    vertexColors: true,
    map: texture,
    shininess: figure ? 38 : 12,
    specular: figure ? 0x56504a : 0x222222,
  })
  mat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader.replace(
      '#include <uv_vertex>',
      `
 #include <uv_vertex>
 vec4 p=vec4(position,1.);
 #ifdef USE_INSTANCING
 p=instanceMatrix*p;
 #endif
 vMapUv=(p.xy+vec2(.52,.86)*p.z)*${figure ? '0.32' : '0.135'};
 `,
    )
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <map_fragment>',
      `
 float grain=texture2D(map,vMapUv).r;
 diffuseColor.rgb*=clamp((grain-.8)*${figure ? '0.72' : '1.48'}+1.,.36,1.23);
 `,
    )
    if (figure) applyObsidian(shader)
  }
  mat.customProgramCacheKey = () => String(figure)
  return mat
}

// Approximate the reflected sky and a bright horizon without a cube map.
// The reflection stays fixed in world space as the sculpture turns.
function applyObsidian(shader) {
  shader.vertexShader =
    'attribute float polish; varying float vPolish;\n' +
    shader.vertexShader.replace(
      '#include <begin_vertex>',
      `
      #include <begin_vertex>
      vPolish = polish;
    `,
    )
  shader.fragmentShader =
    'varying float vPolish;\n' +
    shader.fragmentShader
      .replace(
        '#include <lights_phong_fragment>',
        `
      #include <lights_phong_fragment>
      if (vPolish > 0.) {
        material.specularShininess = mix(40., 240., vPolish * vPolish);
        material.specularColor = vec3(.042);
      }
    `,
      )
      .replace(
        '#include <envmap_fragment>',
        `
      #include <envmap_fragment>
      if (vPolish > 0.) {
        vec3 eye = normalize(vViewPosition);
        vec3 r = inverseTransformDirection(reflect(-eye, normal), viewMatrix);
        float edge = 1. - clamp(dot(normal,eye),0.,1.);
        float fresnel = .042 + .958 * pow(edge,5.);
        float blur = mix(.24,.045,vPolish);
        float horizon = smoothstep(.14-blur,.14+blur,r.z);
        vec3 sky = mix(vec3(.115,.105,.10),vec3(.34,.46,.68),horizon);
        sky *= 1. - .75 * smoothstep(.18,.85,r.z);
        float rim = dot(r.xy, normalize(vec2(-.82,-.57)));
        sky += vec3(.64,.78,1.) * smoothstep(.94-blur,.995,rim);
        float glint = dot(r,normalize(vec3(.72,-.52,.46)));
        sky += vec3(1.3,1.55,1.85) * smoothstep(.94-blur*.46,.98,glint);
        outgoingLight += sky * fresnel * vPolish * clamp(grain+.16,.55,1.);
      }
    `,
      )
}
