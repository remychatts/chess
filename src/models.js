import { hotRock, heatSurface } from './heat.js'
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
  'Obsidian • Polished': 0x23212c,
  'Obsidian • Carved': 0x302c36,
  'Obsidian • Relief': 0x393640,
  Jet: 0x141018,
  Recess: 0x080608,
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
  const data = new DataView(buffer),
    pos = new Float32Array(count * 3),
    normal = new Int8Array(count * 3),
    color = new Uint8Array(count * 3)
  for (let i = 0; i < count; i++) {
    const offset = start + i * 10,
      c = colors[bytes[offset + 9]]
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
  const Index = count > 65535 ? Uint32Array : Uint16Array
  g.setIndex(
    new T.BufferAttribute(new Index(buffer.slice(start + 10 * count)), 1),
  )
  g.computeBoundingBox()
  return g
}
export function stone(texture, figure = false, checkHeat) {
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
 ${checkHeat ? 'tilePosition=p.xy;' : ''}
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
    if (checkHeat) {
      shader.uniforms.checkHeat = checkHeat
      shader.vertexShader = 'varying vec2 tilePosition;\n' + shader.vertexShader
      shader.fragmentShader =
        hotRock +
        shader.fragmentShader.replace(
          '#include <color_fragment>',
          '#include <color_fragment>' + heatSurface,
        )
    }
  }
  mat.customProgramCacheKey = () => (checkHeat ? 'tile' : String(figure))
  return mat
}
