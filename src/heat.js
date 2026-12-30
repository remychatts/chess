import * as T from 'three'

// Measure the gap between the two nearest seeds. Distort the fractures
// with the marble grain so they follow the surface across all four leaves.
export const hotRock = `
uniform vec3 checkHeat;
varying vec2 tilePosition;
float fracture(vec2 p) {
  vec2 nearest = vec2(10.);
  for (int x=-1; x<=1; x++) for (int y=-1; y<=1; y++) {
    vec2 offset = vec2(x,y);
    vec2 id = floor(p)+offset;
    vec2 seed = fract(sin(vec2(dot(id,vec2(41.,73.)),dot(id,vec2(29.,113.))))*4375.);
    vec2 delta = offset+.15+.7*seed-fract(p);
    float d = dot(delta,delta);
    nearest = vec2(min(nearest.x,d),min(nearest.y,max(nearest.x,d)));
  }
  return nearest.y-nearest.x;
}
`

export const heatSurface = `
  vec2 local = tilePosition-checkHeat.xy;
  if (checkHeat.z > 0. && max(abs(local.x),abs(local.y)) < 1.4) {
    float seam = fracture(local*2.7 + (grain-.8)*vec2(.55,-.36));
    float crust = smoothstep(.63,1.,grain);
    float molten = exp(-seam*12.) * (.35+.9*crust);
    float heat = checkHeat.z*(.12+.85*crust*crust+molten);
    diffuseColor.rgb *= vec3(.09,.015,.009);
    totalEmissiveRadiance += heat*vec3(.78,.009,.001)
      + molten*molten*vec3(1.,.29,.022);
  }
`

// The lining fits inside the opening, with the leaves folding away from it.
// Wrap the stone courses around the corners with a continuous perimeter UV.
export function shaft(marble) {
  const material = new T.ShaderMaterial({
    side: T.BackSide,
    uniforms: { marble: { value: marble }, time: { value: 0 } },
    vertexShader: `
      varying vec3 v;
      void main(){
        v=position;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader: `
      uniform sampler2D marble;
      uniform float time;
      varying vec3 v;
      void main(){
        vec2 p=v.xy/1.37;
        float u=abs(p.x)>abs(p.y) ? (p.x>0. ? 1.+p.y : 5.-p.y)
                                  : (p.y>0. ? 3.-p.x : 7.+p.x);
        float depth=2.-v.z;
        vec2 uv=vec2(u,depth);
        float grain=texture2D(marble,uv*.24).r;
        vec2 blocks=uv*vec2(1.5,2.15);
        blocks.x+=.5*mod(floor(blocks.y),2.);
        vec2 edge=abs(fract(blocks)-.5);
        float joint=max(edge.x,edge.y)+(grain-.8)*.08;
        float bevel=1.-smoothstep(.41,.49,joint);
        float stone=(.16+.84*bevel)*pow(grain,3.);
        // Two rising, differently scaled currents break up the flame tips.
        vec2 flow=vec2(u*.5,depth*.16+time*.65);
        float fire=texture2D(marble,flow).r;
        fire+=.48*texture2D(marble,flow*2.+vec2(0.,time*.3)).r;
        float tip=sin(15.708*u+4.*fire+time*5.)*sin(3.927*u-time*8.);
        float blaze=smoothstep(1.12,1.46,fire+.26*depth-.36+.34*tip);
        vec3 color=stone*(vec3(.16,.095,.075)+vec3(.49,.094,.012)*fire*depth);
        color+=blaze*blaze*vec3(1.6,.32*blaze,.015);
        gl_FragColor=vec4(color,1.);
        #include <colorspace_fragment>
      }`,
  })
  const lining = new T.Mesh(new T.BoxGeometry(2.74, 2.74, 4), material)
  lining.position.z = -2.015
  return lining
}
