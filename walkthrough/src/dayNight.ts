import * as THREE from 'three';
import { Sky } from 'three/addons/objects/Sky.js';
import type { UpgradedMaterials } from './materials';
import {
  clampDateIso,
  computeHoustonSkyEphemeris,
  formatCompassBearing,
  NORTHWEST_MALL_LAT,
  type SkyEphemeris,
} from './astronomy';

export interface MallLightCluster {
  pos: [number, number, number];
  color: [number, number, number];
  energy: number;
  zone: 'court' | 'foodcourt' | 'concourse' | 'porch' | 'exterior' | string;
  count: number;
}

export interface DayNightState {
  dateIso: string;
  tzLabel: 'CST' | 'CDT';
  hour: number; // 0..24
  paused: boolean;
  speed: number; // multiplier
  sunElevationDeg: number;
  sunAzimuthDeg: number;
  sunCompass: string;
  moonElevationDeg: number;
  moonAzimuthDeg: number;
  moonCompass: string;
  moonIllumination: number;
  moonPhaseName: string;
  moonPhaseIcon: string;
  phaseLabel: string;
  skyDescription: string;
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = clamp((x - edge0) / (edge1 - edge0), 0, 1);
  return t * t * (3 - 2 * t);
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

function todayDateIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return clampDateIso(`${y}-${m}-${d}`);
}

const NIGHT_DOME_VERT = /* glsl */ `
  varying vec3 vWorldDir;
  void main() {
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vWorldDir = normalize(position);
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

const NIGHT_DOME_FRAG = /* glsl */ `
  uniform vec3 uZenithColor;
  uniform vec3 uHorizonColor;
  uniform vec3 uGroundColor;
  uniform float uOpacity;
  varying vec3 vWorldDir;
  void main() {
    float h = normalize(vWorldDir).y;
    vec3 col;
    if (h >= 0.0) {
      float t = pow(clamp(h, 0.0, 1.0), 0.55);
      col = mix(uHorizonColor, uZenithColor, t);
    } else {
      float t = pow(clamp(-h, 0.0, 1.0), 0.45);
      col = mix(uHorizonColor, uGroundColor, t);
    }
    gl_FragColor = vec4(col, uOpacity);
  }
`;

const STAR_VERT = /* glsl */ `
  attribute float aSize;
  attribute float aPhase;
  uniform float uTime;
  uniform float uOpacity;
  varying float vAlpha;
  void main() {
    vec3 rotPos = mat3(modelMatrix) * position;
    float horizFade = smoothstep(40.0, 520.0, rotPos.y);
    vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
    float twinkle = 0.72 + 0.28 * sin(uTime * 1.8 + aPhase * 6.2831);
    vAlpha = uOpacity * twinkle * horizFade;
    gl_PointSize = aSize * (280.0 / max(80.0, -mvPos.z));
    gl_Position = projectionMatrix * mvPos;
  }
`;

const STAR_FRAG = /* glsl */ `
  varying float vAlpha;
  void main() {
    if (vAlpha <= 0.005) discard;
    vec2 p = gl_PointCoord - vec2(0.5);
    float d = length(p);
    if (d > 0.5) discard;
    float core = smoothstep(0.5, 0.05, d);
    gl_FragColor = vec4(0.92, 0.95, 1.0, core * vAlpha);
  }
`;

const MOON_VERT = /* glsl */ `
  varying vec3 vWorldNormal;
  varying vec3 vLocalPos;
  void main() {
    vLocalPos = normalize(position);
    vWorldNormal = normalize(mat3(modelMatrix) * normal);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

const MOON_FRAG = /* glsl */ `
  uniform vec3 uSunDir;
  uniform float uDayFactor;
  uniform float uOpacity;
  varying vec3 vWorldNormal;
  varying vec3 vLocalPos;

  float mHash(vec3 p) {
    p = fract(p * 0.3183099 + 0.1);
    p *= 17.0;
    return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
  }

  float mNoise(vec3 x) {
    vec3 i = floor(x);
    vec3 f = fract(x);
    f = f * f * (3.0 - 2.0 * f);
    return mix(
      mix(mix(mHash(i + vec3(0,0,0)), mHash(i + vec3(1,0,0)), f.x),
          mix(mHash(i + vec3(0,1,0)), mHash(i + vec3(1,1,0)), f.x), f.y),
      mix(mix(mHash(i + vec3(0,0,1)), mHash(i + vec3(1,0,1)), f.x),
          mix(mHash(i + vec3(0,1,1)), mHash(i + vec3(1,1,1)), f.x), f.y),
      f.z
    );
  }

  void main() {
    vec3 n = normalize(vWorldNormal);
    float ndl = dot(n, normalize(uSunDir));
    // Soft lunar regolith terminator (Oren-Nayar / Lommel-Seeliger-like flat disc brightness)
    float lit = smoothstep(-0.04, 0.08, ndl) * (0.72 + 0.28 * pow(max(ndl, 0.0), 0.35));
    float maria = 0.65 * mNoise(vLocalPos * 3.4) + 0.35 * mNoise(vLocalPos * 7.8);
    vec3 albedo = mix(vec3(0.58, 0.61, 0.66), vec3(0.95, 0.96, 0.99), smoothstep(0.28, 0.72, maria));
    float earthshine = 0.035 * (1.0 - uDayFactor);
    vec3 col = albedo * (lit + earthshine);
    // In bright daytime, only the sunlit crescent/gibbous part stands out against the blue sky
    float alpha = uOpacity * mix(1.0, clamp(lit * 1.15, 0.0, 1.0), uDayFactor * 0.95);
    if (alpha < 0.01) discard;
    gl_FragColor = vec4(col, alpha);
  }
`;

// Volumetric-style layered cumulus/stratocumulus cloud helpers injected into Preetham Sky shader
const CLOUD_GLSL_HELPERS = /* glsl */ `
uniform float uSkyGain;
uniform float uCloudTime;
uniform float uCloudCoverage;
uniform float uCloudDayFactor;
uniform float uCloudGoldenFactor;
uniform vec3 uCloudSunColor;
uniform vec3 uCloudShadowColor;

float nwmHash(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float nwmNoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(nwmHash(i + vec2(0.0, 0.0)), nwmHash(i + vec2(1.0, 0.0)), u.x),
    mix(nwmHash(i + vec2(0.0, 1.0)), nwmHash(i + vec2(1.0, 1.0)), u.x),
    u.y
  );
}

float nwmFbm(vec2 p) {
  float v = 0.0;
  float a = 0.5;
  mat2 rot = mat2(0.80, -0.60, 0.60, 0.80);
  for (int i = 0; i < 5; i++) {
    v += a * nwmNoise(p);
    p = rot * p * 2.03 + vec2(13.7, 29.1);
    a *= 0.5;
  }
  return v;
}

vec3 nwmCompositeClouds(vec3 skyCol, vec3 viewDir, vec3 sunDir) {
  if (uCloudDayFactor <= 0.01) return skyCol;

  // Smooth horizon feather eliminates any seam band at viewDir.y == 0
  float elev = clamp(viewDir.y, 0.0, 1.0);
  float aboveHoriz = smoothstep(-0.015, 0.075, viewDir.y);

  // Sculpt a crisp, photographic cobalt-azure Houston sky dome overhead (matching Court.png, Dining.png & A.png)
  float zenithCurve = pow(elev, 0.52);
  vec3 azureZenith = vec3(0.065, 0.22, 0.60);
  vec3 azureHorizon = vec3(0.45, 0.61, 0.80);
  vec3 crispDaySky = mix(azureHorizon, azureZenith, zenithCurve);
  // Subtle solar haze glow near the sun disc
  float sunCos = max(dot(viewDir, sunDir), 0.0);
  crispDaySky += vec3(0.28, 0.24, 0.16) * pow(sunCos, 6.0) * (1.0 - elev * 0.45);
  // Blend Preetham sunset/golden-hour warmth seamlessly into crisp azure daytime sky
  float blueSkyWeight = uCloudDayFactor * (1.0 - uCloudGoldenFactor * 0.72) * aboveHoriz;
  vec3 baseSky = mix(skyCol, crispDaySky, blueSkyWeight * 0.90);

  if (elev <= 0.005) return baseSky;

  // Perspective dome projection gives crisp sculpted cumulus puffs through skylights & natural receding horizon
  vec2 uv = viewDir.xz / (elev + 0.22);
  vec2 drift = vec2(uCloudTime * 0.007, uCloudTime * 0.003);

  // Domain-warped multi-scale FBM remapped out of Central-Limit range [0.30..0.70] -> [0..1] for bold clouds & clear blue gaps!
  vec2 q = vec2(
    (nwmFbm(uv * 0.52 + drift) - 0.5) * 1.45,
    (nwmFbm(uv * 0.52 + vec2(5.2, 1.3) - drift * 0.5) - 0.5) * 1.45
  );
  float rawCumulus = nwmFbm(uv * 0.82 + q * 0.68 + drift * 1.1);
  float remapped = clamp((rawCumulus - 0.30) / 0.38, 0.0, 1.0);
  float billowDetail = clamp((nwmFbm(uv * 2.25 - drift * 0.8) - 0.30) / 0.40, 0.0, 1.0);
  float cloudShape = remapped * 0.76 + billowDetail * 0.24;
  float cumulus = smoothstep(0.52 - uCloudCoverage * 0.18, 0.80, cloudShape);

  // High wispy cirrus streaks
  float rawCirrus = nwmFbm(uv * vec2(1.45, 0.55) + vec2(8.7, 3.1) + drift * 0.4);
  float cirrus = smoothstep(0.62, 0.86, clamp((rawCirrus - 0.30) / 0.40, 0.0, 1.0)) * 0.34;

  // Volumetric-style self-shadowing sampled along sun direction
  vec2 sunStep = normalize(sunDir.xz + vec2(0.0001)) * 0.16;
  float rawLit = nwmFbm((uv + sunStep) * 0.82 + q * 0.68 + drift * 1.1);
  float litRemapped = clamp((rawLit - 0.30) / 0.38, 0.0, 1.0);
  float selfShadow = clamp(0.54 + (remapped - litRemapped) * 3.2, 0.18, 1.0);
  float silverLining = pow(sunCos, 8.0) * 0.36 + pow(sunCos, 36.0) * 0.32;

  vec3 cloudCol = mix(uCloudShadowColor, uCloudSunColor, selfShadow);
  cloudCol += uCloudSunColor * silverLining * (1.0 - cumulus * 0.4);

  // Fade clouds gently near horizon so atmospheric perspective stays seamless
  float horizonFade = smoothstep(0.025, 0.22, elev);
  float density = clamp((cumulus * 0.92 + cirrus) * horizonFade * uCloudDayFactor, 0.0, 0.95);

  return mix(baseSky, cloudCol, density);
}
`;

interface RuntimeLightCluster {
  pos: THREE.Vector3;
  color: THREE.Color;
  basePower: number;
  distance: number;
  zone: string;
  isCoolSkyFill: boolean;
}

interface PooledLightSlot {
  light: THREE.PointLight;
  assignedIdx: number;
  currentIntensity: number;
  targetIntensity: number;
}

export class DayNightSystem {
  public hour = 10.5; // Default 10:30 AM crisp late-morning architectural light
  public paused = false;
  public speed = 1.0;

  private readonly scene: THREE.Scene;
  private readonly renderer: THREE.WebGLRenderer;
  private readonly materials: UpgradedMaterials;
  private readonly isTouchDevice: boolean;

  // Main scene sky & atmosphere
  private readonly sky: Sky;
  private readonly nightDome: THREE.Mesh;
  private readonly nightDomeMat: THREE.ShaderMaterial;
  private readonly stars: THREE.Points;
  private readonly starMat: THREE.ShaderMaterial;
  private readonly moonMesh: THREE.Mesh;
  private readonly moonMat: THREE.ShaderMaterial;
  private readonly moonGlow: THREE.Sprite;
  private readonly fog: THREE.FogExp2;

  // Dual PMREM environments: live cloudy exterior sky IBL + warm architectural interior mall IBL
  private readonly pmrem: THREE.PMREMGenerator;
  private readonly envScene: THREE.Scene;
  private readonly envSky: Sky;
  private readonly envNightDomeMat: THREE.ShaderMaterial;
  private exteriorEnvRT: THREE.WebGLRenderTarget | null = null;

  private readonly interiorEnvScene: THREE.Scene;
  private readonly interiorSkylightMat: THREE.MeshBasicMaterial;
  private readonly interiorFloorMat: THREE.MeshBasicMaterial;
  private interiorEnvRT: THREE.WebGLRenderTarget | null = null;
  private usingInteriorEnv = false;

  private lastEnvSunElev = -999;
  private lastEnvSunAz = -999;
  private lastEnvTimeMs = 0;

  // Lights
  private readonly sunLight: THREE.DirectionalLight;
  private readonly hemiLight: THREE.HemisphereLight;
  private readonly bounceLight: THREE.DirectionalLight;

  // Dynamic proximity-pooled architectural lights (fed directly from Blender's 337 lights)
  private readonly clusters: RuntimeLightCluster[] = [];
  private readonly lightPool: PooledLightSlot[] = [];
  private lastPoolQueryPos = new THREE.Vector3(9999, 9999, 9999);
  private poolRefreshTimer = 99;

  // Smooth interior/exterior spatial adaptation
  private interiorBlend = 0; // 0 = outside, 1 = inside enclosed mall
  private skylightBlend = 0; // 0 = roofed concourse, 1 = under open skylight vault/rotunda
  private currentShadowHalfExtent = 95;
  private readonly lastCamForward = new THREE.Vector3(0, 0, -1);

  public dateIso: string = todayDateIso();
  private ephemeris: SkyEphemeris = computeHoustonSkyEphemeris(this.dateIso, 10.5);
  private readonly sunDir = new THREE.Vector3();
  private readonly moonDir = new THREE.Vector3();
  private elapsedSec = 0;
  private sunElevationDeg = 45;
  private sunAzimuthDeg = 120;

  // Reusable colors
  private readonly cSunNoon = new THREE.Color(0xfff4e4);
  private readonly cSunGold = new THREE.Color(0xff9646);
  private readonly cSunDawn = new THREE.Color(0xff6730);
  private readonly cMoon = new THREE.Color(0x9ab8e8);
  private readonly cFogDay = new THREE.Color(0xc5d6e8);
  private readonly cFogGold = new THREE.Color(0xd89d6d);
  private readonly cFogTwilight = new THREE.Color(0x233152);
  private readonly cFogNight = new THREE.Color(0x070d1a);
  private readonly tmpColor = new THREE.Color();
  private readonly tmpColor2 = new THREE.Color();
  private readonly bearingCos: number;
  private readonly bearingSin: number;

  constructor(
    scene: THREE.Scene,
    renderer: THREE.WebGLRenderer,
    materials: UpgradedMaterials,
    blenderLights: MallLightCluster[] = [],
    isTouchDevice = false,
    mallBearingDeg = 0,
    initialDateIso?: string,
  ) {
    this.scene = scene;
    this.renderer = renderer;
    this.materials = materials;
    this.isTouchDevice = isTouchDevice;
    if (initialDateIso) {
      this.dateIso = clampDateIso(initialDateIso);
    }
    const bearingRad = THREE.MathUtils.degToRad(mallBearingDeg);
    this.bearingCos = Math.cos(bearingRad);
    this.bearingSin = Math.sin(bearingRad);

    // Physical atmospheric sky dome with volumetric-style clouds
    this.sky = this.createCalibratedSky(6000);
    this.sky.userData.skipGtao = true;
    this.scene.add(this.sky);

    // Night/twilight seamless dome layered inside the sky
    this.nightDomeMat = new THREE.ShaderMaterial({
      vertexShader: NIGHT_DOME_VERT,
      fragmentShader: NIGHT_DOME_FRAG,
      uniforms: {
        uZenithColor: { value: new THREE.Color(0x030712) },
        uHorizonColor: { value: new THREE.Color(0x13203b) },
        uGroundColor: { value: new THREE.Color(0x06090f) },
        uOpacity: { value: 0.0 },
      },
      side: THREE.BackSide,
      transparent: true,
      depthWrite: false,
    });
    this.nightDome = new THREE.Mesh(new THREE.SphereGeometry(5200, 32, 20), this.nightDomeMat);
    this.nightDome.userData.skipGtao = true;
    this.scene.add(this.nightDome);

    // Starfield (full celestial sphere rotated by Houston latitude & Local Sidereal Time)
    const { points, mat } = this.createStarfield();
    this.stars = points;
    this.stars.userData.skipGtao = true;
    this.starMat = mat;
    this.scene.add(this.stars);

    // Physically lit lunar sphere (renders true waxing/waning phase from solar direction) + subtle halo
    const moonGeo = new THREE.SphereGeometry(62, 32, 24);
    this.moonMat = new THREE.ShaderMaterial({
      vertexShader: MOON_VERT,
      fragmentShader: MOON_FRAG,
      uniforms: {
        uSunDir: { value: new THREE.Vector3(0, 1, 0) },
        uDayFactor: { value: 0.0 },
        uOpacity: { value: 1.0 },
      },
      transparent: true,
      depthWrite: false,
      fog: false,
    });
    this.moonMesh = new THREE.Mesh(moonGeo, this.moonMat);
    this.moonMesh.userData.skipGtao = true;
    this.scene.add(this.moonMesh);

    const glowTex = this.createRadialGlowTexture();
    const glowMat = new THREE.SpriteMaterial({
      map: glowTex,
      color: 0x9fc0f5,
      transparent: true,
      opacity: 0.45,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      fog: false,
    });
    this.moonGlow = new THREE.Sprite(glowMat);
    this.moonGlow.scale.set(520, 520, 1);
    this.moonGlow.userData.skipGtao = true;
    this.scene.add(this.moonGlow);

    // Subtle exponential atmospheric aerial perspective
    this.fog = new THREE.FogExp2(0xbfd4e8, 0.00032);
    this.scene.fog = this.fog;

    // Live exterior PMREM sky scene (includes dynamic clouds + warm ground bounce)
    this.pmrem = new THREE.PMREMGenerator(this.renderer);
    this.pmrem.compileEquirectangularShader();
    this.envScene = new THREE.Scene();
    this.envSky = this.createCalibratedSky(100);
    this.envScene.add(this.envSky);
    this.envNightDomeMat = this.nightDomeMat.clone();
    const envNightDome = new THREE.Mesh(new THREE.SphereGeometry(85, 24, 16), this.envNightDomeMat);
    this.envScene.add(envNightDome);

    // Dedicated warm architectural Interior PMREM scene (gives terrazzo floors, glass, brass & chrome genuine mall reflections)
    const { envScene: intScene, skylightMat, floorMat } = this.createInteriorEnvScene();
    this.interiorEnvScene = intScene;
    this.interiorSkylightMat = skylightMat;
    this.interiorFloorMat = floorMat;

    // Primary shadow-casting celestial light (4096×4096 on desktop for razor-sharp skylight mullion shafts)
    const shadowRes = isTouchDevice ? 2048 : 4096;
    this.sunLight = new THREE.DirectionalLight(0xfff4e4, 4.4);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(shadowRes, shadowRes);
    this.sunLight.shadow.camera.near = 10;
    this.sunLight.shadow.camera.far = 650;
    const d = 95;
    this.sunLight.shadow.camera.left = -d;
    this.sunLight.shadow.camera.right = d;
    this.sunLight.shadow.camera.top = d;
    this.sunLight.shadow.camera.bottom = -d;
    this.sunLight.shadow.bias = -0.00035;
    this.sunLight.shadow.normalBias = 0.024;
    this.scene.add(this.sunLight);
    this.scene.add(this.sunLight.target);

    // Hemisphere skylight / warm ground bounce (dynamically attenuated inside enclosed concourses)
    this.hemiLight = new THREE.HemisphereLight(0x8ec0f2, 0x6b5f52, 0.5);
    this.scene.add(this.hemiLight);

    // Opposite-side architectural bounce light
    this.bounceLight = new THREE.DirectionalLight(0xc8d8ee, 0.22);
    this.scene.add(this.bounceLight);

    this.initArchitecturalLightPool(blenderLights);
    this.applySolarState(true);
  }

  private createCalibratedSky(scale: number): Sky {
    const sky = new Sky();
    sky.scale.setScalar(scale);
    const mat = sky.material;
    mat.uniforms['uSkyGain'] = { value: 0.56 };
    mat.uniforms['uCloudTime'] = { value: 0.0 };
    mat.uniforms['uCloudCoverage'] = { value: 0.44 };
    mat.uniforms['uCloudDayFactor'] = { value: 1.0 };
    mat.uniforms['uCloudGoldenFactor'] = { value: 0.0 };
    mat.uniforms['uCloudSunColor'] = { value: new THREE.Color(1.08, 1.06, 1.02) };
    mat.uniforms['uCloudShadowColor'] = { value: new THREE.Color(0.36, 0.47, 0.64) };

    mat.fragmentShader = mat.fragmentShader
      .replace('uniform float mieDirectionalG;', `uniform float mieDirectionalG;\n${CLOUD_GLSL_HELPERS}`)
      .replace(
        'gl_FragColor = vec4( retColor, 1.0 );',
        `vec3 calSky = retColor * uSkyGain;
         vec3 cloudSky = nwmCompositeClouds(calSky, direction, vSunDirection);
         gl_FragColor = vec4( cloudSky, 1.0 );`,
      );
    mat.needsUpdate = true;
    return sky;
  }

  private createInteriorEnvScene(): {
    envScene: THREE.Scene;
    skylightMat: THREE.MeshBasicMaterial;
    floorMat: THREE.MeshBasicMaterial;
  } {
    const envScene = new THREE.Scene();

    // Dark warm concourse shell (prevents uniform grey washout in reflections & recesses)
    const wallMat = new THREE.MeshBasicMaterial({ color: 0x1b1510, side: THREE.BackSide });
    const room = new THREE.Mesh(new THREE.BoxGeometry(24, 10, 32), wallMat);
    envScene.add(room);

    // Warm cream mall acoustic ceiling bounce
    const ceilMat = new THREE.MeshBasicMaterial({ color: 0x5c4833 });
    const ceil = new THREE.Mesh(new THREE.PlaneGeometry(24, 32), ceilMat);
    ceil.position.set(0, 4.95, 0);
    ceil.rotation.x = Math.PI / 2;
    envScene.add(ceil);

    // Warm travertine/limestone floor bounce underneath
    const floorMat = new THREE.MeshBasicMaterial({ color: 0x453525 });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(24, 32), floorMat);
    floor.position.set(0, -4.95, 0);
    floor.rotation.x = -Math.PI / 2;
    envScene.add(floor);

    // Overhead skylight aperture (modulated dynamically by daylight vs night!)
    const skylightMat = new THREE.MeshBasicMaterial({ color: 0x6ea2d8 });
    const skylight = new THREE.Mesh(new THREE.PlaneGeometry(8.5, 9.5), skylightMat);
    skylight.position.set(0, 4.9, 0);
    skylight.rotation.x = Math.PI / 2;
    envScene.add(skylight);

    // Soft warm fluorescent cove strips + recessed can specular spots (warm terrazzo reflections without sharp glass dots!)
    const coveMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.45, 1.15, 0.82) });
    for (const s of [-1, 1]) {
      const strip = new THREE.Mesh(new THREE.PlaneGeometry(0.55, 22), coveMat);
      strip.position.set(s * 6.5, 4.82, 0);
      strip.rotation.x = Math.PI / 2;
      envScene.add(strip);
    }

    const canMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.65, 1.25, 0.82) });
    const canGeo = new THREE.CircleGeometry(0.55, 12);
    for (let z = -12; z <= 12; z += 4.5) {
      for (const x of [-3.2, 3.2]) {
        const can = new THREE.Mesh(canGeo, canMat);
        can.position.set(x, 4.86, z);
        can.rotation.x = Math.PI / 2;
        envScene.add(can);
      }
    }

    // Subtle warm backlit portal glow at north/south ends of the reflection box
    const portalMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.85, 0.68, 0.48) });
    const northPortal = new THREE.Mesh(new THREE.PlaneGeometry(7.5, 4.2), portalMat);
    northPortal.position.set(0, -1.2, -15.8);
    envScene.add(northPortal);

    return { envScene, skylightMat, floorMat };
  }

  private createStarfield(): { points: THREE.Points; mat: THREE.ShaderMaterial } {
    const count = 2400;
    const positions = new Float32Array(count * 3);
    const sizes = new Float32Array(count);
    const phases = new Float32Array(count);

    let seed = 1337;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };

    for (let i = 0; i < count; i++) {
      const u = rand();
      const v = rand();
      const theta = u * Math.PI * 2;
      const phi = Math.acos(lerp(-1.0, 1.0, v));
      const r = 4600;
      positions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      positions[i * 3 + 1] = r * Math.cos(phi);
      positions[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
      sizes[i] = 1.4 + Math.pow(rand(), 3) * 3.8;
      phases[i] = rand();
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    geo.setAttribute('aSize', new THREE.BufferAttribute(sizes, 1));
    geo.setAttribute('aPhase', new THREE.BufferAttribute(phases, 1));

    const mat = new THREE.ShaderMaterial({
      vertexShader: STAR_VERT,
      fragmentShader: STAR_FRAG,
      uniforms: {
        uTime: { value: 0 },
        uOpacity: { value: 0 },
      },
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });

    return { points: new THREE.Points(geo, mat), mat };
  }

  private createRadialGlowTexture(): THREE.CanvasTexture {
    const c = document.createElement('canvas');
    c.width = 128;
    c.height = 128;
    const ctx = c.getContext('2d')!;
    const g = ctx.createRadialGradient(64, 64, 4, 64, 64, 64);
    g.addColorStop(0, 'rgba(235, 244, 255, 0.9)');
    g.addColorStop(0.25, 'rgba(175, 205, 250, 0.38)');
    g.addColorStop(0.65, 'rgba(120, 160, 230, 0.08)');
    g.addColorStop(1, 'rgba(120, 160, 230, 0.0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 128, 128);
    const tex = new THREE.CanvasTexture(c);
    tex.needsUpdate = true;
    return tex;
  }

  private initArchitecturalLightPool(blenderLights: MallLightCluster[]): void {
    const warmTungsten = new THREE.Color(0xffc882);

    // Convert exported Blender light clusters into physically calibrated Three.js point lights
    for (const cl of blenderLights) {
      const c = new THREE.Color().setRGB(cl.color[0], cl.color[1], cl.color[2], THREE.LinearSRGBColorSpace);
      const isCoolSkyFill = cl.color[2] > cl.color[0] * 1.12;
      if (!isCoolSkyFill) {
        // Gently warm architectural interior lights toward cozy 3200K mall halogen/fluorescent warmth
        c.lerp(warmTungsten, 0.36);
      }

      // Drop light positions slightly below ceiling soffits & skylights so omnidirectional point lights
      // illuminate walls/floors softly without burning white circular glare spots onto acoustic ceiling tiles or skylight glass
      let ly = cl.pos[1];
      let power: number;
      let distance: number;
      if (cl.zone === 'court') {
        ly = clamp(ly - 0.55, 1.8, 4.6);
        power = clamp(9 + Math.sqrt(cl.energy) * 0.95, 12, 42);
        distance = 22;
      } else if (cl.zone === 'foodcourt') {
        ly = clamp(ly - 0.65, 1.8, 4.2);
        power = clamp(10 + Math.sqrt(cl.energy) * 0.82, 12, 36);
        distance = 20;
      } else if (cl.zone === 'porch') {
        ly = clamp(ly - 0.55, 1.8, 3.6);
        power = clamp(8 + Math.sqrt(cl.energy) * 0.72, 10, 30);
        distance = 17;
      } else {
        // Concourse / gallery indirect pools (warm cozy pools like From A.png & Arcade.png without ceiling hotspots)
        ly = clamp(ly - 0.6, 1.75, 2.85);
        power = clamp(7 + Math.sqrt(cl.energy) * 0.68, 9, 26);
        distance = 17;
      }

      this.clusters.push({
        pos: new THREE.Vector3(cl.pos[0], ly, cl.pos[2]),
        color: c,
        basePower: power,
        distance,
        zone: cl.zone,
        isCoolSkyFill,
      });
    }

    // Add exterior evening/night washes ONLY for facades that don't already have Blender porch lights
    const exteriorSpecs: Array<{ pos: [number, number, number]; color: number; power: number; distance: number }> = [
      { pos: [0, 4.4, 57.5], color: 0xffc882, power: 120, distance: 34 },
      { pos: [-120.2, 4.8, -61.0], color: 0xffcb8a, power: 95, distance: 30 },
      { pos: [168.2, 5.5, 63.0], color: 0xffb870, power: 155, distance: 42 },
      { pos: [228.0, 5.5, 63.0], color: 0xffb870, power: 155, distance: 42 },
      { pos: [-197.0, 5.5, 41.1], color: 0xffca88, power: 125, distance: 36 },
      { pos: [-145.4, 5.5, -67.5], color: 0xffca88, power: 115, distance: 34 },
    ];
    for (const s of exteriorSpecs) {
      const wx = s.pos[0] * this.bearingCos - s.pos[2] * this.bearingSin;
      const wz = s.pos[0] * this.bearingSin + s.pos[2] * this.bearingCos;
      this.clusters.push({
        pos: new THREE.Vector3(wx, s.pos[1], wz),
        color: new THREE.Color(s.color),
        basePower: s.power,
        distance: s.distance,
        zone: 'exterior',
        isCoolSkyFill: false,
      });
    }

    // Fixed high-efficiency GPU light pool (keeps shader uniform count compact & 60 FPS everywhere)
    const poolSize = this.isTouchDevice ? 8 : 14;
    for (let i = 0; i < poolSize; i++) {
      const light = new THREE.PointLight(0xffd299, 0, 22, 1.75);
      light.visible = false;
      this.scene.add(light);
      this.lightPool.push({
        light,
        assignedIdx: -1,
        currentIntensity: 0,
        targetIntensity: 0,
      });
    }
  }

  /**
   * Computes smooth [interiorFactor, skylightOpenness] in [0..1] from world camera coordinates (meters).
   */
  private sampleSpatialZone(pos: THREE.Vector3): { interior: number; skylight: number } {
    // Inverse-rotate world coordinates back into axis-aligned mall plan space
    const x = pos.x * this.bearingCos + pos.z * this.bearingSin;
    const y = pos.y;
    const z = -pos.x * this.bearingSin + pos.z * this.bearingCos;

    if (y < -1.0 || y > 14.5) {
      return { interior: 0, skylight: 0 };
    }

    // Smooth rectangular box membership helper (1 inside, smoothly feathered over `pad` meters at boundaries)
    const boxMask = (x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, pad: number) => {
      const mx = smoothstep(x0 - pad, x0 + pad, x) * (1 - smoothstep(x1 - pad, x1 + pad, x));
      const my = smoothstep(y0 - 0.5, y0 + 0.5, y) * (1 - smoothstep(y1 - pad * 0.6, y1 + pad * 0.6, y));
      const mz = smoothstep(z0 - pad, z0 + pad, z) * (1 - smoothstep(z1 - pad, z1 + pad, z));
      return mx * my * mz;
    };

    // Main mall footprint, North Food Court wing, Center Court skylight well, Foley's Walk vault
    const mainBody = boxMask(-122, 122, 0, 6.2, -49.2, 49.2, 2.2);
    const northWing = boxMask(-25, 25, 0, 7.6, -73.0, -14.0, 2.2);
    const courtWell = boxMask(-13.2, 13.2, 0, 14.0, -17.5, 8.2, 1.6);
    const foleysWalk = boxMask(72, 117, 0, 9.2, -4.5, 5.2, 1.6);
    const entB = boxMask(73, 86, 0, 6.0, 48, 55.5, 1.6);
    const entC = boxMask(-61, -48, 0, 6.0, 48, 55.5, 1.6);

    const interior = clamp(Math.max(mainBody, northWing, courtWell, foleysWalk, entB, entC), 0, 1);

    // Skylight aperture openness inside mall (Center Court 40x40 vault, Food Court circular rotunda, Foley's Walk vault)
    const underCourt = boxMask(-14.5, 14.5, 0, 14.2, -19.0, 9.5, 4.5);
    const underRotunda = clamp(1 - Math.hypot(x - 0.15, z + 36.45) / 10.5, 0, 1);
    const underFoleys = boxMask(73, 116, 0, 9.5, -5.5, 6.0, 3.0);
    const skylight = clamp(Math.max(underCourt, underRotunda * 0.85, underFoleys * 0.9), 0, 1);

    return { interior, skylight };
  }

  private refreshPooledLights(
    playerPos: THREE.Vector3,
    camForward: THREE.Vector3,
    dayFactor: number,
    archPower: number,
  ): void {
    const scored: Array<{ idx: number; score: number; intensity: number }> = [];

    for (let i = 0; i < this.clusters.length; i++) {
      const cl = this.clusters[i];
      const dx = cl.pos.x - playerPos.x;
      const dy = cl.pos.y - playerPos.y;
      const dz = cl.pos.z - playerPos.z;
      const distSq = dx * dx + dy * dy + dz * dz;
      const maxRange = cl.zone === 'exterior' ? 110 : 72;
      if (distSq > maxRange * maxRange) continue;

      let mult: number;
      if (cl.zone === 'exterior') {
        mult = archPower;
      } else if (cl.isCoolSkyFill && cl.zone === 'porch') {
        // Cool outdoor evening sky bounce only subtle during twilight/night
        mult = archPower * 0.22;
      } else if (cl.zone === 'porch') {
        // Entrance A/B/C porch & gallery lights: gentle in bright daylight (avoids white canopy glare), rich warm at dusk/night!
        const localZ = -cl.pos.x * this.bearingSin + cl.pos.z * this.bearingCos;
        const isOutsidePorch = localZ < -73.0 || localZ > 54.5;
        mult = isOutsidePorch ? lerp(0.18, 0.85, archPower) : lerp(0.55, 0.95, archPower);
      } else if (cl.isCoolSkyFill) {
        // Subtle daylight skylight bounce under Center Court & Rotunda
        mult = lerp(0.12, 0.34, dayFactor);
      } else {
        // Warm interior architectural lighting: cozy warm all day (Dining.png, From A.png), richer at evening/night (Palais.png, B.png)
        mult = lerp(0.62, 1.02, archPower);
      }

      const effIntensity = cl.basePower * mult;
      if (effIntensity < 0.8) continue;

      const dist = Math.sqrt(distSq) + 2.0;
      // Gentle bias toward lights in front of camera so hallways ahead glow richly
      const invD = 1.0 / dist;
      const dotFwd = (dx * camForward.x + dy * camForward.y + dz * camForward.z) * invD;
      const viewWeight = 0.72 + Math.max(0, dotFwd) * 0.45;
      const score = (effIntensity * viewWeight) / (dist * dist * 0.14 + dist);

      scored.push({ idx: i, score, intensity: effIntensity });
    }

    scored.sort((a, b) => b.score - a.score);
    const chosen = scored.slice(0, this.lightPool.length);

    // Keep already-assigned slots stable where possible so transitions are silky-smooth
    const chosenMap = new Map<number, number>();
    for (const c of chosen) chosenMap.set(c.idx, c.intensity);

    const usedSlots = new Set<number>();
    const keptClusters = new Set<number>();

    for (let s = 0; s < this.lightPool.length; s++) {
      const slot = this.lightPool[s];
      if (slot.assignedIdx >= 0 && chosenMap.has(slot.assignedIdx)) {
        slot.targetIntensity = chosenMap.get(slot.assignedIdx)!;
        usedSlots.add(s);
        keptClusters.add(slot.assignedIdx);
      } else {
        slot.targetIntensity = 0;
      }
    }

    const toAssign = chosen.filter((c) => !keptClusters.has(c.idx));
    let assignPtr = 0;
    for (let s = 0; s < this.lightPool.length && assignPtr < toAssign.length; s++) {
      if (usedSlots.has(s)) continue;
      const slot = this.lightPool[s];
      const next = toAssign[assignPtr++];
      const cl = this.clusters[next.idx];
      slot.assignedIdx = next.idx;
      slot.light.position.copy(cl.pos);
      slot.light.color.copy(cl.color);
      slot.light.distance = cl.distance;
      slot.targetIntensity = next.intensity;
      slot.currentIntensity = Math.min(slot.currentIntensity, next.intensity * 0.35);
      usedSlots.add(s);
    }
  }

  public setDate(dateIso: string, forceEnvUpdate = true): void {
    this.dateIso = clampDateIso(dateIso);
    this.applySolarState(forceEnvUpdate);
  }

  public getDate(): string {
    return this.dateIso;
  }

  public setHour(hour: number, forceEnvUpdate = false): void {
    this.hour = ((hour % 24) + 24) % 24;
    this.applySolarState(forceEnvUpdate);
  }

  public togglePause(): boolean {
    this.paused = !this.paused;
    return this.paused;
  }

  public setSpeed(speed: number): void {
    this.speed = speed;
  }

  public update(dt: number, playerPosition: THREE.Vector3, cameraDirection?: THREE.Vector3): void {
    this.elapsedSec += dt;
    this.starMat.uniforms.uTime.value = this.elapsedSec;
    this.sky.material.uniforms['uCloudTime'].value = this.elapsedSec;
    this.envSky.material.uniforms['uCloudTime'].value = this.elapsedSec;

    if (cameraDirection) {
      this.lastCamForward.copy(cameraDirection);
    }

    if (!this.paused) {
      // Base rate at 1x: 1 full 24h cycle in 4 minutes
      this.hour = (this.hour + dt * 0.1 * this.speed) % 24;
    }

    // Smoothly adapt ambient/IBL/exposure between exterior sky and warm interior mall
    const zone = this.sampleSpatialZone(playerPosition);
    const blendRate = Math.min(1, dt * 4.5);
    this.interiorBlend = lerp(this.interiorBlend, zone.interior, blendRate);
    this.skylightBlend = lerp(this.skylightBlend, zone.skylight, blendRate);

    this.applySolarState(false);

    // Refresh pooled architectural light assignments when camera moves or periodically
    this.poolRefreshTimer += dt;
    const moved = playerPosition.distanceToSquared(this.lastPoolQueryPos) > 0.36;
    if (moved || this.poolRefreshTimer > 0.25) {
      this.lastPoolQueryPos.copy(playerPosition);
      this.poolRefreshTimer = 0;
      const dayFactor = smoothstep(-2, 16, this.sunElevationDeg);
      const archPower = smoothstep(6, -3, this.sunElevationDeg);
      this.refreshPooledLights(playerPosition, this.lastCamForward, dayFactor, archPower);
    }

    // Smooth intensity fades on pooled lights
    const fadeAlpha = Math.min(1, dt * 6.5);
    for (const slot of this.lightPool) {
      slot.currentIntensity = lerp(slot.currentIntensity, slot.targetIntensity, fadeAlpha);
      slot.light.intensity = slot.currentIntensity;
      slot.light.visible = slot.currentIntensity > 0.15;
    }

    // Update adaptive shadow frustum & sky centering
    this.updateShadowFrustum(playerPosition);
  }

  /**
   * Snap spatial interior/exterior adaptation & pooled lights immediately (for teleporting / screenshots).
   */
  public snapToCamera(playerPosition: THREE.Vector3, cameraDirection?: THREE.Vector3): void {
    if (cameraDirection) {
      this.lastCamForward.copy(cameraDirection);
    }
    const zone = this.sampleSpatialZone(playerPosition);
    this.interiorBlend = zone.interior;
    this.skylightBlend = zone.skylight;
    this.applySolarState(true);

    const dayFactor = smoothstep(-2, 16, this.sunElevationDeg);
    const archPower = smoothstep(6, -3, this.sunElevationDeg);
    this.refreshPooledLights(playerPosition, this.lastCamForward, dayFactor, archPower);
    for (const slot of this.lightPool) {
      slot.currentIntensity = slot.targetIntensity;
      slot.light.intensity = slot.currentIntensity;
      slot.light.visible = slot.currentIntensity > 0.15;
    }
    this.lastPoolQueryPos.copy(playerPosition);
    this.updateShadowFrustum(playerPosition);
  }

  private updateShadowFrustum(targetPos: THREE.Vector3): void {
    const isDay = this.sunElevationDeg > -1.5;
    const activeDir = isDay ? this.sunDir : this.moonDir;
    const dist = 240;

    // Tighten shadow frustum when inside or near ground for razor-sharp skylight mullion shafts, widen when flying high
    const altFactor = smoothstep(5.5, 26.0, targetPos.y);
    const targetHalfExtent = lerp(46, 128, altFactor * (1 - this.interiorBlend * 0.7));
    this.currentShadowHalfExtent = lerp(this.currentShadowHalfExtent, targetHalfExtent, 0.12);

    const cam = this.sunLight.shadow.camera;
    if (Math.abs(cam.right - this.currentShadowHalfExtent) > 0.35) {
      const d = this.currentShadowHalfExtent;
      cam.left = -d;
      cam.right = d;
      cam.top = d;
      cam.bottom = -d;
      cam.updateProjectionMatrix();
    }

    // Fine snapping keeps shadow edges crisp without crawling
    const snap = 0.5;
    const tx = Math.round(targetPos.x / snap) * snap;
    const tz = Math.round(targetPos.z / snap) * snap;
    const ty = clamp(targetPos.y, 0, 18);

    this.sunLight.target.position.set(tx, ty, tz);
    this.sunLight.position.set(
      tx + activeDir.x * dist,
      ty + Math.max(activeDir.y, 0.08) * dist,
      tz + activeDir.z * dist,
    );
    this.sunLight.target.updateMatrixWorld();

    // Keep sky domes centered on player so horizon stays infinite
    this.sky.position.set(targetPos.x, 0, targetPos.z);
    this.nightDome.position.set(targetPos.x, 0, targetPos.z);
    this.stars.position.set(targetPos.x, 0, targetPos.z);

    // Moon follows sky sphere around player
    const moonDist = 3900;
    this.moonMesh.position.set(
      targetPos.x + this.moonDir.x * moonDist,
      this.moonDir.y * moonDist,
      targetPos.z + this.moonDir.z * moonDist,
    );
    this.moonGlow.position.copy(this.moonMesh.position);
  }

  private applySolarState(forceEnv: boolean): void {
    // True astronomical Sun & Moon ephemeris for Northwest Mall, Houston, TX (1968–2100, America/Chicago)
    const eph = computeHoustonSkyEphemeris(this.dateIso, this.hour);
    this.ephemeris = eph;

    this.sunElevationDeg = eph.sun.altitudeDeg;
    this.sunAzimuthDeg = eph.sun.azimuthDeg;
    this.sunDir.set(eph.sun.dir[0], eph.sun.dir[1], eph.sun.dir[2]).normalize();
    this.moonDir.set(eph.moon.dir[0], eph.moon.dir[1], eph.moon.dir[2]).normalize();

    // Rotate starfield celestial sphere around Houston's North Celestial Pole (+29.8 deg True North) by Local Sidereal Time
    const latRad = THREE.MathUtils.degToRad(NORTHWEST_MALL_LAT);
    this.stars.rotation.order = 'XYZ';
    this.stars.rotation.set(-(Math.PI * 0.5 - latRad), -eph.lstRad, 0);

    const dayFactor = smoothstep(-2, 16, this.sunElevationDeg);
    const goldenFactor = smoothstep(-4, 6, this.sunElevationDeg) * (1 - smoothstep(10, 28, this.sunElevationDeg));
    const twilightFactor = smoothstep(-12, -2, this.sunElevationDeg) * (1 - smoothstep(0, 10, this.sunElevationDeg));
    const nightFactor = 1 - smoothstep(-6, 5, this.sunElevationDeg);

    // Cloud lighting tint (crisp warm white by day, apricot-gold at sunset, dusk slate-violet at twilight)
    const cloudSunCol = this.tmpColor
      .setRGB(1.06, 1.05, 1.02)
      .lerp(new THREE.Color(1.22, 0.72, 0.44), goldenFactor * 0.85)
      .lerp(new THREE.Color(0.52, 0.42, 0.58), twilightFactor * 0.75);
    const cloudShadowCol = this.tmpColor2
      .setRGB(0.36, 0.48, 0.66)
      .lerp(new THREE.Color(0.42, 0.34, 0.46), goldenFactor * 0.8)
      .lerp(new THREE.Color(0.14, 0.18, 0.3), twilightFactor * 0.85);

    const applySkyUniforms = (skyObj: Sky, isEnv: boolean) => {
      const u = skyObj.material.uniforms;
      u['turbidity'].value = lerp(1.6, 6.2, goldenFactor);
      u['rayleigh'].value = lerp(2.5, 3.8, goldenFactor);
      u['mieCoefficient'].value = lerp(0.0025, 0.0085, goldenFactor);
      u['mieDirectionalG'].value = lerp(0.84, 0.91, goldenFactor);
      u['uSkyGain'].value = isEnv ? lerp(0.58, 0.7, goldenFactor) : lerp(0.54, 0.68, goldenFactor);
      u['uCloudDayFactor'].value = clamp(smoothstep(-7, 5, this.sunElevationDeg), 0, 1);
      u['uCloudGoldenFactor'].value = goldenFactor;
      u['uCloudSunColor'].value.copy(cloudSunCol);
      u['uCloudShadowColor'].value.copy(cloudShadowCol);

      const clampedSun = this.sunDir.clone();
      clampedSun.y = Math.max(clampedSun.y, -0.05);
      clampedSun.normalize();
      u['sunPosition'].value.copy(clampedSun);
    };
    applySkyUniforms(this.sky, false);
    applySkyUniforms(this.envSky, true);

    // Night dome overlay smoothly fades in through blue hour into midnight
    const nightDomeOpacity = clamp(1 - smoothstep(-7, 2, this.sunElevationDeg), 0, 0.985);
    this.nightDomeMat.uniforms.uOpacity.value = nightDomeOpacity;
    this.envNightDomeMat.uniforms.uOpacity.value = nightDomeOpacity;

    const horizonNight = this.tmpColor.copy(this.cFogNight).lerp(this.cFogTwilight, twilightFactor * 0.85);
    this.nightDomeMat.uniforms.uHorizonColor.value.copy(horizonNight);
    this.envNightDomeMat.uniforms.uHorizonColor.value.copy(horizonNight);

    // Stars & physically phased Moon visibility (visible at night and faintly by day when high & bright)
    const starVis = smoothstep(-2, -10, this.sunElevationDeg);
    this.starMat.uniforms.uOpacity.value = starVis;
    this.stars.visible = starVis > 0.01;

    const moonAltDeg = eph.moon.altitudeDeg;
    const moonIllum = eph.moon.illumination;
    const moonAbove = smoothstep(-1.5, 4.0, moonAltDeg);
    const moonDayFade = lerp(1.0, 0.42 * smoothstep(0.14, 0.75, moonIllum), dayFactor);
    const moonVis = clamp(moonAbove * moonDayFade, 0, 1);

    this.moonMat.uniforms.uSunDir.value.copy(this.sunDir);
    this.moonMat.uniforms.uDayFactor.value = dayFactor;
    this.moonMat.uniforms.uOpacity.value = moonVis;
    this.moonMesh.visible = moonAbove > 0.01 && moonVis > 0.015;

    const moonHaloVis = clamp(nightFactor * moonAbove * (0.15 + 0.85 * moonIllum), 0, 1);
    this.moonGlow.visible = moonHaloVis > 0.02;
    (this.moonGlow.material as THREE.SpriteMaterial).opacity = 0.48 * moonHaloVis;

    // Directional Sun vs Moon Light (crisp warm Texas sun by day; phase-scaled moonlight when moon is up at night)
    if (this.sunElevationDeg > -1.5) {
      const sunStrength = smoothstep(-1.5, 14, this.sunElevationDeg);
      const colorMix = smoothstep(0, 26, this.sunElevationDeg);
      this.tmpColor.copy(this.cSunDawn).lerp(this.cSunGold, smoothstep(-1, 10, this.sunElevationDeg));
      this.tmpColor.lerp(this.cSunNoon, colorMix);
      this.sunLight.color.copy(this.tmpColor);
      this.sunLight.intensity = lerp(0.65, 5.2, sunStrength);
    } else {
      const moonStrength = smoothstep(0, 25, moonAltDeg);
      const phaseScale = 0.12 + 0.88 * moonIllum;
      this.sunLight.color.copy(this.cMoon);
      this.sunLight.intensity = lerp(0.06, 0.42 * phaseScale, moonStrength);
    }

    // Dual-zone Hemisphere & Bounce Light:
    // Lower exterior sky fill preserves deep, crisp architectural shadow contrast (A.png, Roof.png, B.png)!
    const extSkyHemi = new THREE.Color(0x13203d)
      .lerp(new THREE.Color(0x405482), twilightFactor)
      .lerp(new THREE.Color(0xffbe8a), goldenFactor * 0.65)
      .lerp(new THREE.Color(0x7fb4e8), dayFactor);
    const extGroundHemi = new THREE.Color(0x090b10)
      .lerp(new THREE.Color(0x523c2c), goldenFactor * 0.7)
      .lerp(new THREE.Color(0x5e5042), dayFactor);

    const intCeilHemi = new THREE.Color(0xffd7a6).lerp(new THREE.Color(0xd2e2f2), this.skylightBlend * dayFactor * 0.38);
    const intFloorHemi = new THREE.Color(0x3a2c1e);

    this.hemiLight.color.copy(extSkyHemi).lerp(intCeilHemi, this.interiorBlend);
    this.hemiLight.groundColor.copy(extGroundHemi).lerp(intFloorHemi, this.interiorBlend);

    const extHemiInt = lerp(0.1, 0.34, dayFactor);
    const intHemiInt = lerp(0.18, 0.36, this.skylightBlend * dayFactor);
    this.hemiLight.intensity = lerp(extHemiInt, intHemiInt, this.interiorBlend);

    // Subtle opposite fill light (kept low so cast shadows stay dark, grounded & photographic)
    this.bounceLight.position.set(-this.sunDir.x * 100, 60, -this.sunDir.z * 100);
    this.bounceLight.color.copy(extSkyHemi);
    this.bounceLight.intensity = lerp(0.05, 0.14, dayFactor) * (1 - this.interiorBlend * 0.8);

    // Dynamic atmospheric fog (crisp exterior aerial perspective, near-zero haze indoors)
    const fogColor = this.tmpColor
      .copy(this.cFogNight)
      .lerp(this.cFogTwilight, twilightFactor)
      .lerp(this.cFogGold, goldenFactor)
      .lerp(this.cFogDay, smoothstep(14, 34, this.sunElevationDeg));
    this.fog.color.copy(fogColor);
    const extFogDensity = lerp(0.0002, 0.00036, goldenFactor * 0.6 + nightFactor * 0.4);
    this.fog.density = lerp(extFogDensity, 0.00004, this.interiorBlend);

    // Calibrated AgX photographic exposure (grounded rich midtones & dark moody nights like B.png)
    const extExposure = lerp(0.9, 0.88, dayFactor);
    const intExposure = lerp(0.98, 0.92, dayFactor * this.skylightBlend);
    this.renderer.toneMappingExposure = lerp(extExposure, intExposure, this.interiorBlend);

    // Automatic Architectural Dusk/Night Emissive Modulation
    const archPower = smoothstep(6, -3, this.sunElevationDeg);

    for (const mat of this.materials.storefrontMaterials) {
      mat.emissiveIntensity = archPower * 0.54;
    }
    for (const mat of this.materials.signMaterials) {
      mat.emissiveIntensity = archPower * 1.15;
    }
    for (const fix of this.materials.interiorFixtures) {
      if (fix.isOutdoorSign) {
        // Outdoor luminous signs subtle by day, vivid at dusk/night
        fix.mat.emissiveIntensity = fix.baseEmissive * lerp(0.42, 1.15, archPower);
      } else {
        // Interior recessed cans, rotunda bulbs, fluorescent coves, directories stay brightly lit day & night
        fix.mat.emissiveIntensity = fix.baseEmissive * lerp(0.92, 1.18, archPower);
      }
    }

    // Skylight & door glass reflects cloudy sky outdoors and stays crystal-clear looking up from inside
    for (const mat of this.materials.glassMaterials) {
      const isShopWin = mat.name.toLowerCase().includes('shop windows');
      mat.envMapIntensity = isShopWin
        ? lerp(0.65, 1.05, dayFactor)
        : lerp(0.9, 1.55, dayFactor) * lerp(1.0, 0.65, this.interiorBlend);
      mat.opacity = isShopWin ? lerp(0.18, 0.24, dayFactor) : lerp(0.11, 0.16, dayFactor);
    }

    // Update interior reflection skylight tint & regenerate PMREM maps when needed
    const now = performance.now();
    const angleDelta =
      Math.abs(this.sunElevationDeg - this.lastEnvSunElev) +
      Math.abs(this.sunAzimuthDeg - this.lastEnvSunAz) * 0.5;
    if (forceEnv || !this.exteriorEnvRT || (angleDelta > 1.8 && now - this.lastEnvTimeMs > 140)) {
      this.rebuildEnvironments(dayFactor, goldenFactor, twilightFactor);
      this.lastEnvSunElev = this.sunElevationDeg;
      this.lastEnvSunAz = this.sunAzimuthDeg;
      this.lastEnvTimeMs = now;
    }

    // Bind active PMREM environment based on interior vs exterior zone & tune environmentIntensity
    const wantInteriorEnv = this.interiorBlend > 0.52;
    if (wantInteriorEnv !== this.usingInteriorEnv || !this.scene.environment) {
      this.usingInteriorEnv = wantInteriorEnv;
      const targetRT = wantInteriorEnv ? this.interiorEnvRT : this.exteriorEnvRT;
      if (targetRT) {
        this.scene.environment = targetRT.texture;
      }
    }
    const extEnvInt = lerp(0.24, 0.62, dayFactor);
    const intEnvInt = lerp(0.55, 0.72, this.skylightBlend * dayFactor * 0.5 + 0.5);
    this.scene.environmentIntensity = lerp(extEnvInt, intEnvInt, this.interiorBlend);
  }

  private rebuildEnvironments(dayFactor: number, goldenFactor: number, twilightFactor: number): void {
    const nextExt = this.pmrem.fromScene(this.envScene, 0.035);
    if (this.exteriorEnvRT) this.exteriorEnvRT.dispose();
    this.exteriorEnvRT = nextExt;

    // Update interior reflection skylight panel to reflect current outside sky time-of-day
    this.interiorSkylightMat.color
      .setHex(0x0b1630)
      .lerp(new THREE.Color(0x3a4d78), twilightFactor)
      .lerp(new THREE.Color(0xdba06e), goldenFactor * 0.7)
      .lerp(new THREE.Color(0x9ac6f0), dayFactor);
    this.interiorFloorMat.color.setHex(0x3b2d20).lerp(new THREE.Color(0x5b4936), dayFactor * 0.6 + 0.4);

    const nextInt = this.pmrem.fromScene(this.interiorEnvScene, 0.04);
    if (this.interiorEnvRT) this.interiorEnvRT.dispose();
    this.interiorEnvRT = nextInt;

    this.scene.environment = (this.usingInteriorEnv ? this.interiorEnvRT : this.exteriorEnvRT).texture;
  }

  public getState(): DayNightState {
    const h = this.hour;
    const e = this.sunElevationDeg;
    const eph = this.ephemeris;
    let phaseLabel = 'Daylight';
    let skyDescription = 'Clear Houston Sky & Clouds';

    if (e < -10) {
      phaseLabel = 'Night';
      skyDescription = eph.moon.altitudeDeg > 0 ? 'Moonlit Sky & Architectural Lights' : 'Starlit Sky & Architectural Lights';
    } else if (e < -2) {
      phaseLabel = h < 12 ? 'Dawn Twilight' : 'Blue Hour';
      skyDescription = 'Civil Twilight • Interior Glow Active';
    } else if (e < 11) {
      phaseLabel = h < 12 ? 'Sunrise' : 'Golden Hour';
      skyDescription = 'Low Warm Sunlight • Long Shadows';
    } else if (e < 30) {
      phaseLabel = h < 12 ? 'Morning' : 'Late Afternoon';
      skyDescription = 'Raking Architectural Sunlight';
    } else if (Math.abs(eph.sun.azimuthDeg - 180) < 16 || e > 72) {
      phaseLabel = 'Solar Noon';
      skyDescription = 'High Overhead Sun • Deep Vault Light';
    } else {
      phaseLabel = h < 12.5 ? 'Late Morning' : 'Afternoon';
      skyDescription = 'Crisp Direct Sun • Skylight Shafts';
    }

    return {
      dateIso: eph.dateIso,
      tzLabel: eph.tzLabel,
      hour: this.hour,
      paused: this.paused,
      speed: this.speed,
      sunElevationDeg: eph.sun.altitudeDeg,
      sunAzimuthDeg: eph.sun.azimuthDeg,
      sunCompass: formatCompassBearing(eph.sun.azimuthDeg),
      moonElevationDeg: eph.moon.altitudeDeg,
      moonAzimuthDeg: eph.moon.azimuthDeg,
      moonCompass: formatCompassBearing(eph.moon.azimuthDeg),
      moonIllumination: eph.moon.illumination,
      moonPhaseName: eph.moon.phaseName,
      moonPhaseIcon: eph.moon.phaseIcon,
      phaseLabel,
      skyDescription,
    };
  }

  public formatClock(): string {
    const totalMin = Math.floor((((this.hour % 24) + 24) % 24) * 60);
    const hh24 = Math.floor(totalMin / 60);
    const mm = totalMin % 60;
    const suffix = hh24 >= 12 ? 'PM' : 'AM';
    const hh12 = hh24 % 12 === 0 ? 12 : hh24 % 12;
    return `${String(hh12).padStart(2, '0')}:${String(mm).padStart(2, '0')} ${suffix}`;
  }

  public dispose(): void {
    if (this.exteriorEnvRT) this.exteriorEnvRT.dispose();
    if (this.interiorEnvRT) this.interiorEnvRT.dispose();
    this.pmrem.dispose();
  }
}
