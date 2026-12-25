import * as THREE from 'three';

export interface MaterialRampSpec {
  c0: [number, number, number]; // linear RGB from Blender ColorRamp stop 0
  c1: [number, number, number]; // linear RGB from Blender ColorRamp stop 1
  scale: number;
  roughness: number;
  metallic: number;
}

export interface InteriorFixtureEntry {
  mat: THREE.MeshStandardMaterial;
  baseEmissive: number;
  isOutdoorSign: boolean;
}

export interface UpgradedMaterials {
  storefrontMaterials: THREE.MeshPhysicalMaterial[];
  glassMaterials: THREE.MeshPhysicalMaterial[];
  signMaterials: THREE.MeshStandardMaterial[];
  interiorFixtures: InteriorFixtureEntry[];
  polishedFloorMaterials: THREE.MeshPhysicalMaterial[];
  dispose: () => void;
}

// Fast deterministic PRNG + 2D tileable value noise for procedural architectural PBR maps
function hash2(ix: number, iy: number, seed: number): number {
  let n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) | 0;
  n = (n ^ (n >>> 13)) * 1274126177;
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}

function hashString(str: string): number {
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0) % 100000;
}

function tileableNoise(u: number, v: number, period: number, seed: number): number {
  const x = u * period;
  const y = v * period;
  const x0 = Math.floor(x);
  const y0 = Math.floor(y);
  const fx = x - x0;
  const fy = y - y0;
  const sx = fx * fx * (3 - 2 * fx);
  const sy = fy * fy * (3 - 2 * fy);

  const ix0 = ((x0 % period) + period) % period;
  const iy0 = ((y0 % period) + period) % period;
  const ix1 = (ix0 + 1) % period;
  const iy1 = (iy0 + 1) % period;

  const a = hash2(ix0, iy0, seed);
  const b = hash2(ix1, iy0, seed);
  const c = hash2(ix0, iy1, seed);
  const d = hash2(ix1, iy1, seed);

  return a + (b - a) * sx + (c + (d - c) * sx - (a + (b - a) * sx)) * sy;
}

function fbmTileable(u: number, v: number, basePeriod: number, octaves: number, seed: number): number {
  let sum = 0;
  let amp = 0.5;
  let norm = 0;
  let p = basePeriod;
  for (let i = 0; i < octaves; i++) {
    sum += tileableNoise(u, v, p, seed + i * 31) * amp;
    norm += amp;
    amp *= 0.5;
    p *= 2;
  }
  return sum / norm;
}

function hexToRgb(hex: string): [number, number, number] {
  const n = parseInt(hex.replace('#', ''), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function linearToSrgbByte(lin: number): number {
  const c = Math.max(0, Math.min(1, lin));
  const s = c <= 0.0031308 ? c * 12.92 : 1.055 * Math.pow(c, 1 / 2.4) - 0.055;
  return Math.max(0, Math.min(255, Math.round(s * 255)));
}

function linearRgbToSrgb(rgb: [number, number, number]): [number, number, number] {
  return [linearToSrgbByte(rgb[0]), linearToSrgbByte(rgb[1]), linearToSrgbByte(rgb[2])];
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

interface PBRTextureSet {
  map: THREE.DataTexture;
  normalMap: THREE.DataTexture;
  roughnessMap: THREE.DataTexture;
}

function buildNormalFromHeight(height: Float32Array, size: number, strength: number): THREE.DataTexture {
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) {
    const ym = (y - 1 + size) % size;
    const yp = (y + 1) % size;
    for (let x = 0; x < size; x++) {
      const xm = (x - 1 + size) % size;
      const xp = (x + 1) % size;

      const hL = height[y * size + xm];
      const hR = height[y * size + xp];
      const hD = height[ym * size + x];
      const hU = height[yp * size + x];

      const dx = (hL - hR) * strength;
      const dy = (hD - hU) * strength;
      const dz = 1.0;
      const invLen = 1.0 / Math.sqrt(dx * dx + dy * dy + dz * dz);

      const idx = (y * size + x) * 4;
      data[idx] = Math.round((dx * invLen * 0.5 + 0.5) * 255);
      data[idx + 1] = Math.round((dy * invLen * 0.5 + 0.5) * 255);
      data[idx + 2] = Math.round((dz * invLen * 0.5 + 0.5) * 255);
      data[idx + 3] = 255;
    }
  }
  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

function makeTexture(
  data: Uint8Array,
  size: number,
  isColor: boolean,
  maxAniso: number,
  rx: number,
  ry: number,
): THREE.DataTexture {
  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(rx, ry);
  tex.anisotropy = maxAniso;
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  if (isColor) {
    tex.colorSpace = THREE.SRGBColorSpace;
  }
  tex.needsUpdate = true;
  return tex;
}

function configureNormal(tex: THREE.DataTexture, maxAniso: number, rx: number, ry: number): THREE.DataTexture {
  tex.repeat.set(rx, ry);
  tex.anisotropy = maxAniso;
  return tex;
}

// 1. Ironspot Brick (Foley's anchor) & Running-Bond Entry Paver Brick
function createBrickSet(
  maxAniso: number,
  cA: [number, number, number] = hexToRgb('#6c4634'),
  cB: [number, number, number] = hexToRgb('#946a52'),
  cMortar: [number, number, number] = hexToRgb('#8b7d6f'),
  rows = 14,
  cols = 6,
  repeat = 2.2,
  ironspots = true,
  seed = 17,
): PBRTextureSet {
  const size = 256;
  const col = new Uint8Array(size * size * 4);
  const rough = new Uint8Array(size * size * 4);
  const height = new Float32Array(size * size);
  const cSpot = hexToRgb('#35221a');

  const mortarU = 0.045;
  const mortarV = 0.11;

  for (let y = 0; y < size; y++) {
    const v = y / size;
    const rowF = v * rows;
    const row = Math.floor(rowF);
    const rv = rowF - row;

    for (let x = 0; x < size; x++) {
      const u = x / size;
      const offset = (row % 2) * 0.5;
      const colF = u * cols + offset;
      const colIdx = Math.floor(colF);
      const ru = colF - colIdx;

      const isMortar = rv < mortarV || ru < mortarU;
      const brickSeed = hash2(colIdx % cols, row % rows, seed);
      const grain = fbmTileable(u, v, 16, 4, seed + 74);
      const speckle = tileableNoise(u, v, 64, seed + 194);

      let r: number;
      let g: number;
      let b: number;
      let hVal: number;
      let rVal: number;

      if (isMortar) {
        const mVar = 0.84 + grain * 0.24;
        r = cMortar[0] * mVar;
        g = cMortar[1] * mVar;
        b = cMortar[2] * mVar;
        hVal = 0.16 + grain * 0.1;
        rVal = 0.92;
      } else {
        const mix = clamp(brickSeed * 0.72 + grain * 0.36 - 0.1, 0, 1);
        r = lerp(cA[0], cB[0], mix);
        g = lerp(cA[1], cB[1], mix);
        b = lerp(cA[2], cB[2], mix);
        if (ironspots && speckle > 0.83) {
          const s = (speckle - 0.83) * 4.0;
          r = lerp(r, cSpot[0], clamp(s, 0, 0.72));
          g = lerp(g, cSpot[1], clamp(s, 0, 0.72));
          b = lerp(b, cSpot[2], clamp(s, 0, 0.72));
        }
        const edgeU = Math.min(ru - mortarU, 1 - ru) * 14;
        const edgeV = Math.min(rv - mortarV, 1 - rv) * 8;
        const bevel = clamp(Math.min(edgeU, edgeV), 0, 1);
        hVal = 0.45 + bevel * 0.42 + grain * 0.12;
        rVal = ironspots ? 0.66 + grain * 0.18 : 0.56 + grain * 0.18;
      }

      const idx = (y * size + x) * 4;
      col[idx] = clamp(Math.round(r), 0, 255);
      col[idx + 1] = clamp(Math.round(g), 0, 255);
      col[idx + 2] = clamp(Math.round(b), 0, 255);
      col[idx + 3] = 255;

      const rvByte = Math.round(clamp(rVal, 0, 1) * 255);
      rough[idx] = rough[idx + 1] = rough[idx + 2] = rvByte;
      rough[idx + 3] = 255;
      height[y * size + x] = hVal;
    }
  }

  return {
    map: makeTexture(col, size, true, maxAniso, repeat, repeat),
    normalMap: configureNormal(buildNormalFromHeight(height, size, 2.6), maxAniso, repeat, repeat),
    roughnessMap: makeTexture(rough, size, false, maxAniso, repeat, repeat),
  };
}

// 2. Fluted Concrete (vertical ribbed concrete piers & bays)
function createFlutedConcreteSet(maxAniso: number): PBRTextureSet {
  const size = 256;
  const col = new Uint8Array(size * size * 4);
  const rough = new Uint8Array(size * size * 4);
  const height = new Float32Array(size * size);

  const cLo = hexToRgb('#9d9385');
  const cHi = hexToRgb('#cfc7b8');

  const flutes = 24;
  for (let y = 0; y < size; y++) {
    const v = y / size;
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const fluteWave = 0.5 + 0.5 * Math.cos(u * flutes * Math.PI * 2);
      const sharpFlute = Math.pow(fluteWave, 0.7);
      const grain = fbmTileable(u, v, 10, 4, 33);
      const fine = tileableNoise(u, v, 48, 71);

      const ao = 0.76 + sharpFlute * 0.24;
      const mix = clamp(grain * 0.65 + fine * 0.25, 0, 1);
      const r = lerp(cLo[0], cHi[0], mix) * ao;
      const g = lerp(cLo[1], cHi[1], mix) * ao;
      const b = lerp(cLo[2], cHi[2], mix) * ao;

      const idx = (y * size + x) * 4;
      col[idx] = clamp(Math.round(r), 0, 255);
      col[idx + 1] = clamp(Math.round(g), 0, 255);
      col[idx + 2] = clamp(Math.round(b), 0, 255);
      col[idx + 3] = 255;

      const rv = Math.round(clamp(0.8 + (1 - sharpFlute) * 0.12 + fine * 0.06, 0, 1) * 255);
      rough[idx] = rough[idx + 1] = rough[idx + 2] = rv;
      rough[idx + 3] = 255;
      height[y * size + x] = sharpFlute * 0.8 + grain * 0.15 + fine * 0.05;
    }
  }

  return {
    map: makeTexture(col, size, true, maxAniso, 1.5, 1.0),
    normalMap: configureNormal(buildNormalFromHeight(height, size, 3.2), maxAniso, 1.5, 1.0),
    roughnessMap: makeTexture(rough, size, false, maxAniso, 1.5, 1.0),
  };
}

// 3. Buff Precast Concrete Panels
function createPrecastSet(
  maxAniso: number,
  hexA: string,
  hexB: string,
  repeat: number,
  panels: boolean,
  seed: number,
): PBRTextureSet {
  const size = 256;
  const col = new Uint8Array(size * size * 4);
  const rough = new Uint8Array(size * size * 4);
  const height = new Float32Array(size * size);

  const cA = hexToRgb(hexA);
  const cB = hexToRgb(hexB);

  for (let y = 0; y < size; y++) {
    const v = y / size;
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const n1 = fbmTileable(u, v, 6, 4, seed);
      const n2 = tileableNoise(u, v, 40, seed + 53);

      let joint = 1.0;
      if (panels) {
        const ju = Math.min(u, 1 - u);
        const jv = Math.min(v, 1 - v);
        if (ju < 0.008 || jv < 0.008) {
          joint = 0.88;
        }
      }

      const mix = clamp(n1 * 0.75 + n2 * 0.25, 0, 1);
      const r = lerp(cA[0], cB[0], mix) * joint;
      const g = lerp(cA[1], cB[1], mix) * joint;
      const b = lerp(cA[2], cB[2], mix) * joint;

      const idx = (y * size + x) * 4;
      col[idx] = clamp(Math.round(r), 0, 255);
      col[idx + 1] = clamp(Math.round(g), 0, 255);
      col[idx + 2] = clamp(Math.round(b), 0, 255);
      col[idx + 3] = 255;

      const rv = Math.round(clamp(0.72 + n1 * 0.16 + (1 - joint) * 0.2, 0, 1) * 255);
      rough[idx] = rough[idx + 1] = rough[idx + 2] = rv;
      rough[idx + 3] = 255;
      height[y * size + x] = (0.55 + n1 * 0.25 + n2 * 0.2) * joint;
    }
  }

  return {
    map: makeTexture(col, size, true, maxAniso, repeat, repeat),
    normalMap: configureNormal(buildNormalFromHeight(height, size, 1.4), maxAniso, repeat, repeat),
    roughnessMap: makeTexture(rough, size, false, maxAniso, repeat, repeat),
  };
}

// 4. Ballasted Gravel Roof / Asphalt Aggregate (high-detail multi-scale, zero visible tiling)
function createAggregateSet(
  maxAniso: number,
  cA: [number, number, number],
  cB: [number, number, number],
  repeat: number,
  baseRough: number,
  normalStrength: number,
  seed: number,
): PBRTextureSet {
  const size = 256;
  const col = new Uint8Array(size * size * 4);
  const rough = new Uint8Array(size * size * 4);
  const height = new Float32Array(size * size);

  for (let y = 0; y < size; y++) {
    const v = y / size;
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const macro = fbmTileable(u, v, 3, 4, seed);
      const mid = fbmTileable(u, v, 14, 3, seed + 13);
      const pebble = tileableNoise(u, v, 48, seed + 31);
      const grit = tileableNoise(u, v, 112, seed + 71);
      const mix = clamp(macro * 0.44 + mid * 0.26 + pebble * 0.2 + grit * 0.1, 0, 1);

      const idx = (y * size + x) * 4;
      col[idx] = clamp(Math.round(lerp(cA[0], cB[0], mix)), 0, 255);
      col[idx + 1] = clamp(Math.round(lerp(cA[1], cB[1], mix)), 0, 255);
      col[idx + 2] = clamp(Math.round(lerp(cA[2], cB[2], mix)), 0, 255);
      col[idx + 3] = 255;

      const rv = Math.round(clamp(baseRough + (1 - pebble) * 0.08 + (macro - 0.5) * 0.06, 0.45, 0.99) * 255);
      rough[idx] = rough[idx + 1] = rough[idx + 2] = rv;
      rough[idx + 3] = 255;
      height[y * size + x] = macro * 0.22 + mid * 0.28 + pebble * 0.32 + grit * 0.18;
    }
  }

  return {
    map: makeTexture(col, size, true, maxAniso, repeat, repeat),
    normalMap: configureNormal(buildNormalFromHeight(height, size, normalStrength), maxAniso, repeat, repeat),
    roughnessMap: makeTexture(rough, size, false, maxAniso, repeat, repeat),
  };
}

// 5. Brushed / Anodized Metal Roughness + Micro-bump
function createMetalSet(
  maxAniso: number,
  hexA: string,
  hexB: string,
  baseRough: number,
  corrugated: boolean,
  seed: number,
): PBRTextureSet {
  const size = 256;
  const col = new Uint8Array(size * size * 4);
  const rough = new Uint8Array(size * size * 4);
  const height = new Float32Array(size * size);

  const cA = hexToRgb(hexA);
  const cB = hexToRgb(hexB);

  for (let y = 0; y < size; y++) {
    const v = y / size;
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const streak = tileableNoise(u, v * 0.15, 32, seed);
      const soft = fbmTileable(u, v, 6, 3, seed + 11);
      const rib = corrugated ? 0.5 + 0.5 * Math.sin(u * 16 * Math.PI * 2) : 0.5;
      const mix = clamp(soft * 0.65 + streak * 0.35, 0, 1);
      const shade = corrugated ? 0.92 + rib * 0.08 : 1.0;

      const idx = (y * size + x) * 4;
      col[idx] = clamp(Math.round(lerp(cA[0], cB[0], mix) * shade), 0, 255);
      col[idx + 1] = clamp(Math.round(lerp(cA[1], cB[1], mix) * shade), 0, 255);
      col[idx + 2] = clamp(Math.round(lerp(cA[2], cB[2], mix) * shade), 0, 255);
      col[idx + 3] = 255;

      const rv = Math.round(clamp(baseRough + (streak - 0.5) * 0.14 + (soft - 0.5) * 0.08, 0.12, 0.85) * 255);
      rough[idx] = rough[idx + 1] = rough[idx + 2] = rv;
      rough[idx + 3] = 255;
      height[y * size + x] = corrugated ? rib * 0.75 + streak * 0.15 : streak * 0.35 + soft * 0.2;
    }
  }

  return {
    map: makeTexture(col, size, true, maxAniso, corrugated ? 2.0 : 1.2, 1.2),
    normalMap: configureNormal(
      buildNormalFromHeight(height, size, corrugated ? 2.0 : 0.45),
      maxAniso,
      corrugated ? 2.0 : 1.2,
      1.2,
    ),
    roughnessMap: makeTexture(rough, size, false, maxAniso, corrugated ? 2.0 : 1.2, 1.2),
  };
}

// 6. Blender Procedural Ramp PBR Synthesizer (exact c0 -> c1 Cycles mottling, stone veining, or wood grain)
type RampGrainMode = 'noise' | 'stone' | 'wood';

function createRampPbrSet(
  maxAniso: number,
  ramp: MaterialRampSpec,
  mode: RampGrainMode,
  size: number,
  repeat: number,
  normalStrength: number,
  seed: number,
): PBRTextureSet {
  const col = new Uint8Array(size * size * 4);
  const rough = new Uint8Array(size * size * 4);
  const height = new Float32Array(size * size);

  const cA = linearRgbToSrgb(ramp.c0);
  const cB = linearRgbToSrgb(ramp.c1);
  const rBase = clamp(ramp.roughness, 0.08, 0.96);

  for (let y = 0; y < size; y++) {
    const v = y / size;
    for (let x = 0; x < size; x++) {
      const u = x / size;
      let mix: number;
      let hVal: number;
      let rDelta: number;

      if (mode === 'wood') {
        // Directional warm maple / oak wood grain
        const warp = fbmTileable(u, v, 4, 3, seed) * 0.16;
        const rings = 0.5 + 0.5 * Math.sin((u * 14 + warp * 12) * Math.PI * 2);
        const fiber = tileableNoise(u, v * 0.25, 48, seed + 29);
        const macro = fbmTileable(u, v, 3, 3, seed + 61);
        mix = clamp(rings * 0.42 + fiber * 0.34 + macro * 0.24, 0, 1);
        hVal = rings * 0.35 + fiber * 0.45 + macro * 0.2;
        rDelta = (fiber - 0.5) * 0.14;
      } else if (mode === 'stone') {
        // Subtle organic limestone / terrazzo veining & mineral fleck
        const warpU = u + (fbmTileable(u, v, 4, 3, seed + 7) - 0.5) * 0.12;
        const warpV = v + (fbmTileable(u, v, 4, 3, seed + 19) - 0.5) * 0.12;
        const cloud = fbmTileable(warpU, warpV, 5, 4, seed);
        const fleck = tileableNoise(u, v, 44, seed + 53);
        mix = clamp(cloud * 0.78 + fleck * 0.22, 0, 1);
        hVal = cloud * 0.5 + fleck * 0.5;
        rDelta = (0.5 - cloud) * 0.1 + (fleck - 0.5) * 0.08;
      } else {
        // Organic Blender TEX_NOISE -> ColorRamp mottling (plaster, cast stone, stucco, turf, asphalt)
        const n1 = fbmTileable(u, v, 5, 4, seed);
        const n2 = tileableNoise(u, v, 32, seed + 41);
        mix = clamp(n1 * 0.76 + n2 * 0.24, 0, 1);
        hVal = n1 * 0.6 + n2 * 0.4;
        rDelta = (n2 - 0.5) * 0.12 + (n1 - 0.5) * 0.08;
      }

      const idx = (y * size + x) * 4;
      col[idx] = clamp(Math.round(lerp(cA[0], cB[0], mix)), 0, 255);
      col[idx + 1] = clamp(Math.round(lerp(cA[1], cB[1], mix)), 0, 255);
      col[idx + 2] = clamp(Math.round(lerp(cA[2], cB[2], mix)), 0, 255);
      col[idx + 3] = 255;

      const rv = Math.round(clamp(rBase + rDelta, 0.06, 0.98) * 255);
      rough[idx] = rough[idx + 1] = rough[idx + 2] = rv;
      rough[idx + 3] = 255;
      height[y * size + x] = hVal;
    }
  }

  return {
    map: makeTexture(col, size, true, maxAniso, repeat, repeat),
    normalMap: configureNormal(buildNormalFromHeight(height, size, normalStrength), maxAniso, repeat, repeat),
    roughnessMap: makeTexture(rough, size, false, maxAniso, repeat, repeat),
  };
}

// 7. Subtle glass age / sky-haze roughness map
function createGlassRoughnessMap(maxAniso: number): THREE.DataTexture {
  const size = 256;
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) {
    const v = y / size;
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const n = fbmTileable(u, v, 8, 4, 404);
      // Matches Blender AGE = 0.075 -> crisp clean architectural glass (0.025–0.09)
      const r = Math.round(clamp(0.025 + n * 0.065, 0.02, 0.14) * 255);
      const idx = (y * size + x) * 4;
      data[idx] = data[idx + 1] = data[idx + 2] = r;
      data[idx + 3] = 255;
    }
  }
  return makeTexture(data, size, false, maxAniso, 1.5, 1.5);
}

export function upgradeMallMaterials(
  root: THREE.Object3D,
  renderer: THREE.WebGLRenderer,
  ramps: Record<string, MaterialRampSpec> = {},
): UpgradedMaterials {
  const maxAniso = Math.min(renderer.capabilities.getMaxAnisotropy(), 16);
  const ownedTextures: THREE.Texture[] = [];
  const track = (set: PBRTextureSet) => {
    ownedTextures.push(set.map, set.normalMap, set.roughnessMap);
    return set;
  };

  // Core bespoke exterior PBR sets (calibrated directly against Blender Cycles stills)
  const brickSet = track(createBrickSet(maxAniso));
  const flutedSet = track(createFlutedConcreteSet(maxAniso));
  const precastSet = track(createPrecastSet(maxAniso, '#bfb29c', '#dcd4c5', 0.85, true, 12));
  const westInfillSet = track(createPrecastSet(maxAniso, '#887b6b', '#b9ab97', 1.1, false, 29));
  const walkwaySet = track(createPrecastSet(maxAniso, '#ada397', '#cbc2b5', 1.0, true, 44));

  // Match Blender Roof.png warm rich brown-taupe ballasted gravel
  const roofRamp = ramps['Ballasted roof'];
  const gravelC0 = roofRamp ? linearRgbToSrgb(roofRamp.c0) : hexToRgb('#564940');
  const gravelC1 = roofRamp ? linearRgbToSrgb(roofRamp.c1) : hexToRgb('#928473');
  const gravelSet = track(createAggregateSet(maxAniso, gravelC0, gravelC1, 0.72, 0.91, 1.85, 61));

  const repairSet = track(createAggregateSet(maxAniso, hexToRgb('#8a8175'), hexToRgb('#b3aca0'), 0.85, 0.88, 1.1, 77));
  const siteAsphaltSet = track(createAggregateSet(maxAniso, hexToRgb('#595753'), hexToRgb('#73706a'), 0.42, 0.86, 1.2, 95));
  const ivoryMetalSet = track(createMetalSet(maxAniso, '#dcd7cb', '#eeeae0', 0.38, false, 108));
  const silverMetalSet = track(createMetalSet(maxAniso, '#b3b2aa', '#e3dfd5', 0.3, false, 121));
  const alumMetalSet = track(createMetalSet(maxAniso, '#737d81', '#959fa3', 0.32, false, 134));
  const bronzeMetalSet = track(createMetalSet(maxAniso, '#774a32', '#9e6949', 0.34, false, 149));
  const glassRough = createGlassRoughnessMap(maxAniso);
  ownedTextures.push(glassRough);

  // Cache dynamically synthesized Blender ColorRamp sets
  const rampSetCache = new Map<string, PBRTextureSet>();
  const getRampSet = (matName: string, ramp: MaterialRampSpec, mode: RampGrainMode, size: number, repeat: number, normalStr: number): PBRTextureSet => {
    const existing = rampSetCache.get(matName);
    if (existing) return existing;
    const set = track(createRampPbrSet(maxAniso, ramp, mode, size, repeat, normalStr, hashString(matName) + 17));
    rampSetCache.set(matName, set);
    return set;
  };

  const upgradedCache = new Map<string, THREE.Material>();
  const storefrontMaterials: THREE.MeshPhysicalMaterial[] = [];
  const glassMaterials: THREE.MeshPhysicalMaterial[] = [];
  const signMaterials: THREE.MeshStandardMaterial[] = [];
  const interiorFixtures: InteriorFixtureEntry[] = [];
  const polishedFloorMaterials: THREE.MeshPhysicalMaterial[] = [];

  const applyPbrSet = (
    mat: THREE.MeshStandardMaterial,
    set: PBRTextureSet,
    normalScale: number,
    metalness: number,
    roughness: number,
    envIntensity = 1.0,
  ) => {
    mat.color.setHex(0xffffff);
    mat.map = set.map;
    mat.normalMap = set.normalMap;
    mat.normalScale.set(normalScale, normalScale);
    mat.roughnessMap = set.roughnessMap;
    mat.roughness = roughness;
    mat.metalness = metalness;
    mat.envMapIntensity = envIntensity;
    mat.needsUpdate = true;
  };

  root.traverse((obj) => {
    if (!(obj instanceof THREE.Mesh)) return;
    const isSign = obj.name.startsWith('Sign_') || obj.name.includes('Mall_Signage');
    const isHexFasteners = obj.name.includes('Hex fasteners') || obj.name.includes('Mall_Fasteners');
    const isGlassMesh = obj.name.includes('Individual lights') || obj.name.includes('Mall_Glazing');
    const isSiteMesh = obj.name.startsWith('Study base') || obj.name.includes('Mall_Site');

    // Keep transparent glass, tiny skylight bolts, and floating signage out of GTAO depth/normal pass
    if (isGlassMesh || isHexFasteners || isSign) {
      obj.userData.skipGtao = true;
    }

    const convertOne = (orig: THREE.Material): THREE.Material => {
      const name = orig.name || '';
      const low = name.toLowerCase();
      const cacheKey = isSign ? `SIGN::${name}` : name;
      const existing = upgradedCache.get(cacheKey);
      if (existing) return existing;

      // 1. Clear Skylight Glazing, Entrance Doors & Shop Windows
      if (name.startsWith('GLASS') || low.includes('shop windows')) {
        const isShopWin = low.includes('shop windows');
        const glassMat = new THREE.MeshPhysicalMaterial({
          name,
          color: new THREE.Color(isShopWin ? 0x3b4d54 : 0xd0e6f2),
          metalness: 0.04,
          roughness: 1.0,
          roughnessMap: glassRough,
          ior: 1.52,
          reflectivity: isShopWin ? 0.78 : 0.65,
          clearcoat: isShopWin ? 0.85 : 0.75,
          clearcoatRoughness: isShopWin ? 0.07 : 0.05,
          transparent: true,
          opacity: isShopWin ? 0.22 : 0.14,
          depthWrite: false,
          side: THREE.DoubleSide,
          envMapIntensity: isShopWin ? 0.95 : 1.55,
        });
        // Match Blender Cycles' visible_glossy=False on interior fill point lights so glass reflects sky/IBL
        // cleanly without artificial floating white point-light polka-dots on skylight panes
        glassMat.onBeforeCompile = (shader) => {
          shader.fragmentShader = shader.fragmentShader.replace(
            'vec3 totalSpecular = reflectedLight.directSpecular + reflectedLight.indirectSpecular;',
            'vec3 totalSpecular = reflectedLight.directSpecular * 0.06 + reflectedLight.indirectSpecular;',
          );
        };
        glassMat.customProgramCacheKey = () => 'nwm-glass-no-point-dots';
        glassMaterials.push(glassMat);
        upgradedCache.set(cacheKey, glassMat);
        return glassMat;
      }

      // 2. Recessed Exterior Storefront Tinted Glass
      if (name === 'Recessed storefronts') {
        const shopMat = new THREE.MeshPhysicalMaterial({
          name,
          color: new THREE.Color(0x14222b),
          metalness: 0.18,
          roughness: 0.08,
          ior: 1.52,
          reflectivity: 0.94,
          clearcoat: 1.0,
          clearcoatRoughness: 0.05,
          envMapIntensity: 2.0,
          emissive: new THREE.Color(0xffc785),
          emissiveIntensity: 0.0,
        });
        storefrontMaterials.push(shopMat);
        upgradedCache.set(cacheKey, shopMat);
        return shopMat;
      }

      // 3. Polished Stone / Limestone / Buff Terrazzo Interior Floors (clearcoat glossy reflections like Dining.png & From A.png)
      const isPolishedFloor =
        low.includes('limestone') ||
        low.includes('buff terrazzo') ||
        low.includes('brown floor inlay') ||
        low.includes('dark stepped tile');
      if (isPolishedFloor) {
        const ramp = ramps[name];
        const phys = new THREE.MeshPhysicalMaterial({
          name,
          color: orig instanceof THREE.MeshStandardMaterial ? orig.color.clone() : new THREE.Color(0xd2c0a7),
          metalness: 0.0,
          roughness: ramp ? clamp(ramp.roughness, 0.16, 0.32) : 0.22,
          ior: 1.5,
          reflectivity: 0.88,
          clearcoat: low.includes('dark stepped') ? 0.36 : 0.44,
          clearcoatRoughness: low.includes('dark stepped') ? 0.2 : 0.16,
          envMapIntensity: 0.95,
        });
        if (ramp) {
          const set = getRampSet(name, ramp, 'stone', 256, 0.72, 0.45);
          phys.color.setHex(0xffffff);
          phys.map = set.map;
          phys.normalMap = set.normalMap;
          phys.normalScale.set(0.14, 0.14);
          phys.roughnessMap = set.roughnessMap;
          phys.roughness = 1.0; // Driven directly by roughnessMap calibrated to Blender's exact roughness
        } else {
          phys.normalMap = precastSet.normalMap;
          phys.normalScale.set(0.14, 0.14);
        }
        polishedFloorMaterials.push(phys);
        upgradedCache.set(cacheKey, phys);
        return phys;
      }

      // 4. Standard PBR Material clone/upgrade
      const std =
        orig instanceof THREE.MeshStandardMaterial
          ? orig.clone()
          : new THREE.MeshStandardMaterial({ name });

      const ramp = ramps[name];

      if (isSign) {
        std.roughness = 0.28;
        std.metalness = 0.2;
        std.envMapIntensity = 1.2;
        std.emissive = new THREE.Color(0xfff1d6);
        std.emissiveIntensity = 0.0;
        signMaterials.push(std);
      } else if (name.includes('ironspot brick')) {
        applyPbrSet(std, brickSet, 0.85, 0.0, 1.0, 0.82);
      } else if (low.startsWith('apron') && low.includes('brick')) {
        // Running-bond brick pavers outside Entrances A, B, C (matching B.png)
        const cA = ramp ? linearRgbToSrgb(ramp.c0) : hexToRgb('#956254');
        const cB = ramp ? linearRgbToSrgb(ramp.c1) : hexToRgb('#bd8f76');
        const apronBrick = track(
          createBrickSet(maxAniso, cA, cB, hexToRgb('#6a5b50'), 10, 5, 1.85, false, hashString(name)),
        );
        applyPbrSet(std, apronBrick, 0.78, 0.0, 1.0, 0.9);
      } else if (name === 'Fluted concrete') {
        if (ramp) {
          // Matches Blender's mottled architectural concrete/plaster (real anchor ribs are 3D geometry)
          const set = getRampSet(name, ramp, 'stone', 256, 0.85, 0.65);
          applyPbrSet(std, set, 0.42, 0.0, 1.0, 0.82);
        } else {
          applyPbrSet(std, flutedSet, 0.45, 0.0, 1.0, 0.82);
        }
      } else if (low.includes('glazing proxy')) {
        // Opaque deep forest-teal recessed architectural wall panels along Foley's Walk & concourses (Arcade.png)
        std.color.setRGB(0.055, 0.145, 0.145, THREE.LinearSRGBColorSpace);
        std.roughness = 0.58;
        std.metalness = 0.04;
        std.normalMap = precastSet.normalMap;
        std.normalScale.set(0.18, 0.18);
        std.envMapIntensity = 0.55;
      } else if (name === 'Buff precast') {
        applyPbrSet(std, precastSet, 0.65, 0.0, 0.95, 0.85);
      } else if (name === 'West infill') {
        applyPbrSet(std, westInfillSet, 0.6, 0.0, 0.95, 0.82);
      } else if (name === 'Walkways') {
        applyPbrSet(std, walkwaySet, 0.55, 0.0, 0.95, 0.82);
        std.polygonOffset = true;
        std.polygonOffsetFactor = -2;
        std.polygonOffsetUnits = -2;
      } else if (name === 'Ballasted roof') {
        applyPbrSet(std, gravelSet, 0.9, 0.0, 1.0, 0.72);
      } else if (name === 'Roof repairs') {
        applyPbrSet(std, repairSet, 0.55, 0.0, 1.0, 0.78);
      } else if (name === 'Matte site') {
        applyPbrSet(std, siteAsphaltSet, 0.65, 0.0, 1.0, 0.68);
        std.polygonOffset = true;
        std.polygonOffsetFactor = 4;
        std.polygonOffsetUnits = 4;
      } else if (name === 'Ivory folded metal') {
        applyPbrSet(std, ivoryMetalSet, 0.65, 0.24, 1.0, 1.15);
      } else if (name === 'Silver caps') {
        applyPbrSet(std, silverMetalSet, 0.35, 0.58, 1.0, 1.45);
      } else if (name === 'Structural aluminum') {
        applyPbrSet(std, alumMetalSet, 0.3, 0.58, 1.0, 1.35);
      } else if (name === 'Bronze') {
        applyPbrSet(std, bronzeMetalSet, 0.4, 0.68, 1.0, 1.4);
      } else if (name === 'EPDM & seals') {
        std.roughness = 0.68;
        std.metalness = 0.1;
        std.envMapIntensity = 0.75;
      } else if (name === 'Mall trim') {
        std.roughness = 0.42;
        std.metalness = 0.28;
        std.envMapIntensity = 1.15;
      } else if (name === 'Well finish') {
        applyPbrSet(std, precastSet, 0.42, 0.0, 0.6, 0.95);
        std.color.setHex(0xb8a38f);
      } else if (low.includes('planting')) {
        // Trees outside Entrance A, potted plant at Entrance B, and Center Court planter grasses
        std.side = THREE.DoubleSide;
        std.roughness = clamp(std.roughness || 0.56, 0.46, 0.7);
        std.metalness = 0.0;
        std.envMapIntensity = 0.85;
      } else if (ramp) {
        // Synthesize exact Blender procedural ColorRamp PBR set (wood, stone, stucco, plaster, asphalt, turf, carpet, etc.)
        const isWood = low.includes('maple') || low.includes('oak') || low.includes('bark');
        const isStoneLike =
          low.includes('cast stone') ||
          low.includes('sandstone') ||
          low.includes('faux stone') ||
          low.includes('laminate');
        const mode: RampGrainMode = isWood ? 'wood' : isStoneLike ? 'stone' : 'noise';
        const isHeroSurface =
          isWood ||
          low.includes('cast stone') ||
          low.includes('warm ceiling') ||
          low.includes('stucco') ||
          low.includes('porcelain') ||
          low.includes('folded steel') ||
          low.includes('asphalt') ||
          low.includes('sidewalk') ||
          low.includes('turf');
        const texSize = isHeroSurface ? 256 : 128;
        const repeat = clamp(Math.sqrt(Math.max(0.25, ramp.scale)) * 0.62, 0.45, 2.4);
        const nStr = low.includes('asphalt') || low.includes('turf') || low.includes('topsoil')
          ? 1.35
          : low.includes('ceiling') || low.includes('porcelain') || low.includes('laminate')
            ? 0.35
            : 0.72;
        const set = getRampSet(name, ramp, mode, texSize, repeat, nStr);
        const nScale = low.includes('ceiling') || low.includes('porcelain') ? 0.2 : isWood ? 0.38 : 0.48;
        applyPbrSet(std, set, nScale, ramp.metallic, 1.0, ramp.metallic > 0.15 ? 1.25 : 0.9);
      } else if (
        low.includes('polished chrome') ||
        low.includes('anodized') ||
        low.includes('satin brass') ||
        low.includes('bronze lip') ||
        low.includes('bronze aluminum') ||
        low.includes('white aluminum')
      ) {
        std.envMapIntensity = 1.45;
      } else {
        std.envMapIntensity = 0.92;
      }

      // Layer True-North site ground surfaces (roadways, parking, curbs, stripes) cleanly above Matte site at high altitudes
      if (low.startsWith('site /')) {
        std.polygonOffset = true;
        if (low.includes('stripe')) {
          std.polygonOffsetFactor = -4;
          std.polygonOffsetUnits = -4;
        } else if (low.includes('curb')) {
          std.polygonOffsetFactor = -3;
          std.polygonOffsetUnits = -3;
        } else if (low.includes('parking')) {
          std.polygonOffsetFactor = -1;
          std.polygonOffsetUnits = -1;
        } else if (low.includes('rail')) {
          std.polygonOffsetFactor = -1;
          std.polygonOffsetUnits = -1;
        } else if (low.includes('roadway')) {
          std.polygonOffsetFactor = 1;
          std.polygonOffsetUnits = 1;
        }
      }

      // 5. Calibrate Emissive Architectural Fixtures & Lit Signage (DoubleSide so recessed ceiling cans always glow down cleanly!)
      const hasEmissive =
        std.emissive && (std.emissive.r > 0.005 || std.emissive.g > 0.005 || std.emissive.b > 0.005);
      if (!isSign && hasEmissive && std.emissiveIntensity > 0.01) {
        const isOutdoorSign =
          low.includes('sign   /') ||
          low.includes('luminous fan') ||
          low.includes('ivory face') ||
          low.includes('cool tubes');
        const origEm = std.emissiveIntensity;
        // Compress Blender Cycles Watts into crisp photographic HDR luminance for AgX + selective Bloom
        const calibrated = clamp(1.0 + Math.log1p(origEm) * 0.85, 0.75, 2.95);
        std.emissiveIntensity = calibrated;
        std.side = THREE.DoubleSide;
        std.polygonOffset = true;
        std.polygonOffsetFactor = -1;
        std.polygonOffsetUnits = -1;
        std.toneMapped = true;
        interiorFixtures.push({
          mat: std,
          baseEmissive: calibrated,
          isOutdoorSign,
        });
      }

      upgradedCache.set(cacheKey, std);
      return std;
    };

    if (Array.isArray(obj.material)) {
      obj.material = obj.material.map(convertOne);
    } else if (obj.material) {
      obj.material = convertOne(obj.material);
    }

    // Shadow tuning: glass lets sunlight through so skylights & glass doors cast sharp shafts; tiny bolts skip shadows
    const hasOnlyGlass =
      isGlassMesh ||
      (!Array.isArray(obj.material) &&
        (obj.material?.name?.startsWith('GLASS') || obj.material?.name?.toLowerCase().includes('shop windows')));

    obj.castShadow = !hasOnlyGlass && !isHexFasteners && !isSiteMesh;
    obj.receiveShadow = !hasOnlyGlass;
  });

  return {
    storefrontMaterials,
    glassMaterials,
    signMaterials,
    interiorFixtures,
    polishedFloorMaterials,
    dispose: () => {
      for (const tex of ownedTextures) tex.dispose();
    },
  };
}
