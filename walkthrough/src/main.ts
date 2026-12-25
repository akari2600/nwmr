import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

import { upgradeMallMaterials, type MaterialRampSpec } from './materials';
import { DayNightSystem, type MallLightCluster } from './dayNight';
import { FPSController, getRotatedViewpoints, type Viewpoint } from './fpsController';
import { LoopMusicPlayer } from './audio';

declare const __HAS_MALL_AUDIO__: boolean;

// Filtered GTAO pass that skips transparent glass, sky domes, fasteners & floating signage
class FilteredGTAOPass extends GTAOPass {
  override render(
    renderer: THREE.WebGLRenderer,
    writeBuffer: THREE.WebGLRenderTarget,
    readBuffer: THREE.WebGLRenderTarget,
    deltaTime: number,
    maskActive: boolean,
  ): void {
    const hidden: Array<{ obj: THREE.Object3D; vis: boolean }> = [];
    this.scene.traverse((object) => {
      if (object.userData?.skipGtao && object.visible) {
        hidden.push({ obj: object, vis: object.visible });
        object.visible = false;
      }
    });
    try {
      super.render(renderer, writeBuffer, readBuffer, deltaTime, maskActive);
    } finally {
      for (const entry of hidden) {
        entry.obj.visible = entry.vis;
      }
    }
  }
}

// Blender-inspired "AgX - Medium High Contrast" photographic finishing grade + sub-LSB de-banding
const FilmicGradeShader = {
  uniforms: {
    tDiffuse: { value: null },
    uContrast: { value: 1.12 },
    uSaturation: { value: 1.10 },
    uVignette: { value: 0.16 },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float uContrast;
    uniform float uSaturation;
    uniform float uVignette;
    varying vec2 vUv;

    float ign(vec2 p) {
      return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715))));
    }

    void main() {
      vec4 texel = texture2D(tDiffuse, vUv);
      vec3 c = texel.rgb;

      // Subtle photographic Medium-High-Contrast S-curve preserving highlight shoulder & rich shadows
      vec3 sCurve = c * c * (3.0 - 2.0 * c);
      c = mix(c, sCurve, (uContrast - 1.0) * 1.45);
      // Slight shadow depth anchor
      c = clamp((c - 0.008) * 1.012, 0.0, 1.0);

      // Gentle saturation lift for warm limestone, terracotta, foliage & Houston sky
      float luma = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c = clamp(mix(vec3(luma), c, uSaturation), 0.0, 1.0);

      // Natural wide-angle architectural optical vignette
      vec2 centered = vUv - 0.5;
      float vig = 1.0 - dot(centered, centered) * uVignette * 2.1;
      c *= clamp(vig, 0.78, 1.0);

      // Triangular-PDF sub-LSB dithering eliminates 8-bit banding on smooth skies & ceilings
      float dither = (ign(gl_FragCoord.xy) - 0.5) / 255.0;
      c = clamp(c + dither, 0.0, 1.0);

      gl_FragColor = vec4(c, texel.a);
    }
  `,
};

declare global {
  interface Window {
    __MALL_DEMO__?: {
      setDate: (dateIso: string) => void;
      setHour: (hour: number) => void;
      setPaused: (paused: boolean) => void;
      goToViewpoint: (index: number) => void;
      setCamera: (pos: [number, number, number], target: [number, number, number], fov?: number) => void;
      setFlyMode: (fly: boolean) => void;
      setHudHidden: (hidden: boolean) => void;
      setSettingsOpen: (open: boolean) => void;
      setGtaoEnabled: (enabled: boolean) => void;
      renderFrame: () => void;
    };
  }
}

async function bootstrap(): Promise<void> {
  const params = new URLSearchParams(window.location.search);

  // Detect touch / mobile viewport (also allows ?touch=1 for previewing touch controls on desktop)
  const isTouchDevice =
    params.get('touch') === '1' ||
    window.matchMedia('(pointer: coarse)').matches ||
    'ontouchstart' in window ||
    navigator.maxTouchPoints > 0;
  const isCompactViewport = window.innerWidth <= 768;

  if (isTouchDevice) {
    document.body.classList.add('is-touch');
  }

  const canvas = document.getElementById('scene') as HTMLCanvasElement;
  const loadingOverlay = document.getElementById('loading-overlay')!;
  const progressFill = document.getElementById('progress-fill') as HTMLElement;
  const loadingStatus = document.getElementById('loading-status')!;
  const enterPrompt = document.getElementById('enter-prompt')!;

  const topbarClock = document.getElementById('topbar-clock')!;
  const btnTopPlay = document.getElementById('btn-top-play')!;
  const topPlayIcon = document.getElementById('top-play-icon')!;
  const btnTopMute = document.getElementById('btn-top-mute')!;
  const topMuteIcon = document.getElementById('top-mute-icon')!;
  const btnSettingsToggle = document.getElementById('btn-settings-toggle')!;
  const settingsPanel = document.getElementById('settings-panel')!;

  const locationReadout = document.getElementById('location-readout')!;
  const btnMode = document.getElementById('btn-mode')!;
  const modeIcon = document.getElementById('mode-icon')!;
  const modeLabel = document.getElementById('mode-label')!;
  const viewpointsBar = document.getElementById('viewpoints-bar')!;

  const btnPlayPause = document.getElementById('btn-play-pause')!;
  const playIcon = document.getElementById('play-icon')!;
  const clockTime = document.getElementById('clock-time')!;
  const phaseBadge = document.getElementById('phase-badge')!;
  const sunMeta = document.getElementById('sun-meta')!;
  const moonMeta = document.getElementById('moon-meta')!;
  const datePicker = document.getElementById('date-picker') as HTMLInputElement;
  const datePresets = document.getElementById('date-presets')!;
  const timeSlider = document.getElementById('time-slider') as HTMLInputElement;
  const speedButtons = document.getElementById('speed-buttons')!;
  const timePresets = document.getElementById('time-presets')!;

  const btnHelp = document.getElementById('btn-help')!;
  const helpModal = document.getElementById('help-modal')!;
  const btnCloseHelp = document.getElementById('btn-close-help')!;

  const btnMute = document.getElementById('btn-mute')!;
  const muteIcon = document.getElementById('mute-icon')!;
  const musicStatus = document.getElementById('music-status')!;
  const musicVolume = document.getElementById('music-volume') as HTMLInputElement;
  const musicPct = document.getElementById('music-pct')!;

  // Collapsible Settings Panel state (starts collapsed on mobile/touch, open on desktop)
  let settingsOpen =
    params.has('panel') ? params.get('panel') === '1' : !(isTouchDevice || isCompactViewport);

  const setSettingsOpen = (open: boolean) => {
    settingsOpen = open;
    settingsPanel.classList.toggle('collapsed', !open);
    btnSettingsToggle.setAttribute('aria-expanded', String(open));
  };
  setSettingsOpen(settingsOpen);

  btnSettingsToggle.addEventListener('click', (e) => {
    e.stopPropagation();
    setSettingsOpen(!settingsOpen);
  });

  // Prevent touches/clicks inside the settings drawer from rotating the viewport
  settingsPanel.addEventListener('pointerdown', (e) => e.stopPropagation());
  settingsPanel.addEventListener('touchstart', (e) => e.stopPropagation(), { passive: true });

  // The soundtrack is a local option. A clean checkout makes no audio requests.
  const music = __HAS_MALL_AUDIO__ ? new LoopMusicPlayer('./audio/disciples-loop.mp3', 0.15) : null;
  if (!music) {
    btnTopMute.style.display = 'none';
    document.querySelector<HTMLElement>('.music-section')!.style.display = 'none';
    document.getElementById('music-shortcut')!.style.display = 'none';
  } else {
    void music.preload();

    const syncMusicUI = () => {
      const st = music.getState();
      const pct = Math.round(st.volume * 100);
      musicVolume.value = String(pct);
      musicPct.textContent = `${pct}%`;
      const isMuted = st.muted || pct === 0;
      btnMute.classList.toggle('muted', isMuted);
      btnTopMute.classList.toggle('muted', isMuted);
      const icon = isMuted ? '🔇' : pct < 35 ? '🔈' : pct < 75 ? '🔉' : '🔊';
      muteIcon.textContent = icon;
      topMuteIcon.textContent = icon;
      if (isMuted) {
        musicStatus.textContent = 'Muted';
      } else {
        musicStatus.textContent = st.playing ? 'Looping seamlessly' : 'Loop • Tap to enable';
      }
    };

    music.onStateChange(syncMusicUI);
    const onToggleMute = (e: Event) => {
      e.stopPropagation();
      music.toggleMute();
    };
    btnMute.addEventListener('click', onToggleMute);
    btnTopMute.addEventListener('click', onToggleMute);
    musicVolume.addEventListener('input', (e) => {
      e.stopPropagation();
      music.setVolume(parseFloat(musicVolume.value) / 100);
    });
    musicVolume.addEventListener('pointerdown', (e) => e.stopPropagation());
  }

  // Optional on-demand still render mode (?still=1) for headless verification on software WebGL
  const stillMode = params.get('still') === '1' || params.get('still') === 'true';
  const dprParam = params.has('dpr') ? parseFloat(params.get('dpr')!) : NaN;
  const maxDpr = Number.isFinite(dprParam) && dprParam > 0 ? dprParam : stillMode ? 1 : isTouchDevice ? 1.75 : 2;

  // Renderer setup (Blender-matched AgX tone mapping + 4K soft shadows)
  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: !stillMode,
    preserveDrawingBuffer: stillMode,
    powerPreference: 'high-performance',
  });
  const pixelRatio = Math.min(window.devicePixelRatio, maxDpr);
  renderer.setPixelRatio(pixelRatio);
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = 0.96;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();

  const camera = new THREE.PerspectiveCamera(
    isCompactViewport ? 68 : 60,
    window.innerWidth / window.innerHeight,
    0.15,
    8000,
  );

  // HDR 4× MSAA Post-processing pipeline (crisp mullions, real-time GTAO, subtle fixture bloom, AgX + filmic grade)
  const composerRT = new THREE.WebGLRenderTarget(
    Math.floor(window.innerWidth * pixelRatio),
    Math.floor(window.innerHeight * pixelRatio),
    {
      type: THREE.HalfFloatType,
      samples: stillMode ? 0 : isTouchDevice ? 2 : 4,
    },
  );
  const composer = new EffectComposer(renderer, composerRT);
  composer.setPixelRatio(pixelRatio);
  composer.setSize(window.innerWidth, window.innerHeight);

  const renderPass = new RenderPass(scene, camera);
  composer.addPass(renderPass);

  // Real-time Ground-Truth Ambient Occlusion (enabled by default on desktop; toggleable via ?gtao=0|1)
  const gtaoEnabled = params.has('gtao') ? params.get('gtao') !== '0' : !isTouchDevice;
  const gtaoPass = new FilteredGTAOPass(
    scene,
    camera,
    Math.floor(window.innerWidth * pixelRatio),
    Math.floor(window.innerHeight * pixelRatio),
  );
  gtaoPass.updateGtaoMaterial({
    radius: 0.92,
    distanceExponent: 1.5,
    thickness: 1.0,
    scale: 1.12,
    samples: 12,
    distanceFallOff: 0.9,
    screenSpaceRadius: false,
  });
  gtaoPass.updatePdMaterial({
    lumaPhi: 8,
    depthPhi: 2,
    normalPhi: 3,
    radius: 6,
    radiusExponent: 2,
    rings: 2,
    samples: 12,
  });
  gtaoPass.output = GTAOPass.OUTPUT.Default;
  gtaoPass.blendIntensity = 0.84;
  gtaoPass.enabled = gtaoEnabled;
  composer.addPass(gtaoPass);

  const bloomPass = new UnrealBloomPass(
    new THREE.Vector2(window.innerWidth, window.innerHeight),
    0.18,
    0.4,
    1.32,
  );
  composer.addPass(bloomPass);

  const outputPass = new OutputPass();
  composer.addPass(outputPass);

  const filmicPass = new ShaderPass(FilmicGradeShader);
  composer.addPass(filmicPass);

  const fps = new FPSController(camera, canvas);

  // Bind Mobile / Touch Virtual Joystick & Vertical/Boost Pads
  const bindTouchControls = () => {
    const joystickZone = document.getElementById('joystick-zone')!;
    const joystickKnob = document.getElementById('joystick-knob')!;
    const touchUp = document.getElementById('touch-up')!;
    const touchDown = document.getElementById('touch-down')!;
    const touchBoost = document.getElementById('touch-boost')!;
    const touchHint = document.getElementById('touch-hint')!;

    let joyTouchId: number | null = null;
    let joyCenterX = 0;
    let joyCenterY = 0;
    const maxRadius = 38;

    const fadeHint = () => {
      touchHint.classList.add('faded');
    };

    const updateJoystick = (clientX: number, clientY: number) => {
      const dx = clientX - joyCenterX;
      const dy = clientY - joyCenterY;
      const dist = Math.hypot(dx, dy);
      const clampedDist = Math.min(dist, maxRadius);
      const angle = Math.atan2(dy, dx);
      const nx = dist > 0.01 ? (Math.cos(angle) * clampedDist) / maxRadius : 0;
      const ny = dist > 0.01 ? (Math.sin(angle) * clampedDist) / maxRadius : 0;

      joystickKnob.style.transform = `translate(${(nx * maxRadius).toFixed(1)}px, ${(ny * maxRadius).toFixed(1)}px)`;
      // Screen Y down is negative forward; right is positive
      fps.setTouchMove(nx, -ny);
    };

    const resetJoystick = () => {
      joyTouchId = null;
      joystickKnob.style.transform = 'translate(0px, 0px)';
      fps.setTouchMove(0, 0);
    };

    joystickZone.addEventListener(
      'touchstart',
      (e) => {
        e.stopPropagation();
        e.preventDefault();
        fadeHint();
        if (joyTouchId !== null) return;
        const t = e.changedTouches[0];
        if (!t) return;
        joyTouchId = t.identifier;
        const rect = joystickZone.getBoundingClientRect();
        joyCenterX = rect.left + rect.width / 2;
        joyCenterY = rect.top + rect.height / 2;
        updateJoystick(t.clientX, t.clientY);
      },
      { passive: false },
    );

    joystickZone.addEventListener(
      'touchmove',
      (e) => {
        e.stopPropagation();
        e.preventDefault();
        if (joyTouchId === null) return;
        for (let i = 0; i < e.changedTouches.length; i++) {
          const t = e.changedTouches[i];
          if (t.identifier === joyTouchId) {
            updateJoystick(t.clientX, t.clientY);
            break;
          }
        }
      },
      { passive: false },
    );

    const onJoyEnd = (e: TouchEvent) => {
      e.stopPropagation();
      if (joyTouchId === null) return;
      for (let i = 0; i < e.changedTouches.length; i++) {
        if (e.changedTouches[i].identifier === joyTouchId) {
          resetJoystick();
          break;
        }
      }
    };
    joystickZone.addEventListener('touchend', onJoyEnd, { passive: true });
    joystickZone.addEventListener('touchcancel', onJoyEnd, { passive: true });

    // Hold Up / Down pads
    const bindHoldButton = (btn: HTMLElement, axisVal: number) => {
      const press = (e: Event) => {
        e.stopPropagation();
        e.preventDefault();
        fadeHint();
        btn.classList.add('active');
        fps.setTouchVertical(axisVal);
      };
      const release = (e: Event) => {
        e.stopPropagation();
        btn.classList.remove('active');
        fps.setTouchVertical(0);
      };
      btn.addEventListener('touchstart', press, { passive: false });
      btn.addEventListener('touchend', release, { passive: true });
      btn.addEventListener('touchcancel', release, { passive: true });
      btn.addEventListener('pointerdown', (e) => {
        if (e.pointerType !== 'touch') press(e);
      });
      btn.addEventListener('pointerup', (e) => {
        if (e.pointerType !== 'touch') release(e);
      });
      btn.addEventListener('pointerleave', (e) => {
        if (e.pointerType !== 'touch') release(e);
      });
    };
    bindHoldButton(touchUp, 1);
    bindHoldButton(touchDown, -1);

    // Boost / Fast Speed toggle
    let boostOn = false;
    const toggleBoost = (e: Event) => {
      e.stopPropagation();
      e.preventDefault();
      fadeHint();
      boostOn = !boostOn;
      touchBoost.classList.toggle('active', boostOn);
      touchBoost.setAttribute('aria-pressed', String(boostOn));
      fps.setTouchSprint(boostOn);
    };
    touchBoost.addEventListener('touchstart', toggleBoost, { passive: false });
    touchBoost.addEventListener('click', (e) => {
      if (!isTouchDevice) toggleBoost(e);
    });

    canvas.addEventListener('touchstart', fadeHint, { passive: true, once: true });
  };
  bindTouchControls();

  // Load manifest first for cache-busting and real-world site bearing (degrees CW from True North)
  loadingStatus.textContent = 'Downloading Northwest Mall geometry…';
  progressFill.style.width = '18%';

  let modelQuery = '';
  let mallBearingDeg = 0;
  try {
    const manifestRes = await fetch(`./models/model-manifest.json?t=${Date.now()}`);
    if (manifestRes.ok) {
      const manifest = (await manifestRes.json()) as {
        exportedAtIso?: string;
        mallBearingDeg?: number;
      };
      if (manifest.exportedAtIso) {
        modelQuery = `?v=${encodeURIComponent(manifest.exportedAtIso)}`;
      }
      if (typeof manifest.mallBearingDeg === 'number' && Number.isFinite(manifest.mallBearingDeg)) {
        mallBearingDeg = manifest.mallBearingDeg;
      }
    }
  } catch {
    // Manifest is optional
  }

  // Build Viewpoints UI in True-North world coordinates
  const viewpoints: Viewpoint[] = getRotatedViewpoints(mallBearingDeg);
  const vpButtons: HTMLButtonElement[] = [];

  const setActiveViewpoint = (idx: number) => {
    const vp = viewpoints[idx];
    if (!vp) return;
    fps.teleportTo(vp);
    locationReadout.textContent = vp.subtitle;
    vpButtons.forEach((b, i) => b.classList.toggle('active', i === idx));
    if (dayNightRef) {
      const fwd = new THREE.Vector3();
      camera.getWorldDirection(fwd);
      dayNightRef.snapToCamera(camera.position, fwd);
    }
    scheduleStillRender();
    // Auto-collapse drawer on mobile after picking a viewpoint so user sees the view immediately
    if (isTouchDevice || window.innerWidth <= 768) {
      setSettingsOpen(false);
    }
  };
  let dayNightRef: DayNightSystem | null = null;
  let scheduleStillRender = (): void => {};

  viewpoints.forEach((vp, i) => {
    const btn = document.createElement('button');
    btn.className = 'vp-btn';
    btn.innerHTML = `<span class="vp-num">${i + 1}</span><span>${vp.label}</span>`;
    btn.title = `${vp.subtitle} (Key ${i + 1})`;
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      setActiveViewpoint(i);
    });
    viewpointsBar.appendChild(btn);
    vpButtons.push(btn);
  });

  const dracoLoader = new DRACOLoader();
  dracoLoader.setDecoderPath('./draco/');
  const loader = new GLTFLoader();
  loader.setDRACOLoader(dracoLoader);

  // Fetch Blender procedural material ramps & clustered architectural lights alongside GLB
  const [gltf, materialRamps, blenderLights] = await Promise.all([
    new Promise<import('three/addons/loaders/GLTFLoader.js').GLTF>((resolve, reject) => {
      loader.load(
        `./models/northwest-mall.glb${modelQuery}`,
        resolve,
        (ev) => {
          if (ev.total > 0) {
            const pct = Math.round((ev.loaded / ev.total) * 58) + 18;
            progressFill.style.width = `${pct}%`;
            const mb = (ev.loaded / (1024 * 1024)).toFixed(1);
            const tot = (ev.total / (1024 * 1024)).toFixed(1);
            loadingStatus.textContent = `Loading model (${mb} / ${tot} MB)…`;
          }
        },
        reject,
      );
    }),
    fetch(`./models/material-ramps.json${modelQuery}`)
      .then((r) => (r.ok ? (r.json() as Promise<Record<string, MaterialRampSpec>>) : {}))
      .catch(() => ({} as Record<string, MaterialRampSpec>)),
    fetch(`./models/mall-lights.json${modelQuery}`)
      .then((r) => (r.ok ? (r.json() as Promise<MallLightCluster[]>) : []))
      .catch(() => [] as MallLightCluster[]),
  ]);
  dracoLoader.dispose();

  loadingStatus.textContent = 'Synthesizing procedural PBR textures & normals…';
  progressFill.style.width = '84%';
  await new Promise((r) => requestAnimationFrame(r));

  const mallRoot = gltf.scene;
  const materials = upgradeMallMaterials(mallRoot, renderer, materialRamps);
  scene.add(mallRoot);

  fps.registerColliders(mallRoot);

  loadingStatus.textContent = 'Initializing atmospheric sky, clouds & IBL…';
  progressFill.style.width = '96%';
  await new Promise((r) => requestAnimationFrame(r));

  const initDateParam = params.get('date') ?? undefined;
  const dayNight = new DayNightSystem(
    scene,
    renderer,
    materials,
    blenderLights,
    isTouchDevice,
    mallBearingDeg,
    initDateParam,
  );
  dayNightRef = dayNight;

  // Set starting viewpoint (Aerial Approach — 2× mall height tilted down into Center Court)
  const initVp = params.has('vp') ? parseInt(params.get('vp')!, 10) : 0;
  const safeVp = Number.isFinite(initVp) && initVp >= 0 && initVp < viewpoints.length ? initVp : 0;
  fps.teleportTo(viewpoints[safeVp]);
  locationReadout.textContent = viewpoints[safeVp].subtitle;
  vpButtons.forEach((b, i) => b.classList.toggle('active', i === safeVp));

  if (params.has('hour')) {
    const h = parseFloat(params.get('hour')!);
    if (Number.isFinite(h)) dayNight.setHour(h, true);
  }
  const initFwd = new THREE.Vector3();
  camera.getWorldDirection(initFwd);
  dayNight.snapToCamera(camera.position, initFwd);
  if (params.get('paused') === '1' || params.get('paused') === 'true') {
    dayNight.paused = true;
  }
  if (params.get('hud') === '0') {
    document.body.classList.add('hud-hidden');
  }

  // Sync UI Helpers
  const touchUpLabel = document.getElementById('touch-up-label')!;
  const touchDownLabel = document.getElementById('touch-down-label')!;

  const syncModeUI = (fly: boolean) => {
    modeIcon.textContent = fly ? '🕊️' : '🚶';
    modeLabel.textContent = fly ? 'Fly' : 'Walk';
    btnMode.classList.toggle('active', fly);
    touchUpLabel.textContent = fly ? 'Up' : 'Jump';
    touchDownLabel.textContent = fly ? 'Down' : 'Duck';
  };
  fps.onModeChange(syncModeUI);
  syncModeUI(fps.flyMode);

  const syncPlayUI = () => {
    const icon = dayNight.paused ? '▶' : '⏸';
    playIcon.textContent = icon;
    topPlayIcon.textContent = icon;
    btnPlayPause.classList.toggle('paused', dayNight.paused);
    btnTopPlay.classList.toggle('paused', dayNight.paused);
    btnPlayPause.setAttribute('aria-pressed', String(dayNight.paused));
  };

  const getTodayIso = () => {
    const now = new Date();
    const y = Math.min(2100, Math.max(1968, now.getFullYear()));
    const m = String(now.getMonth() + 1).padStart(2, '0');
    const d = String(now.getDate()).padStart(2, '0');
    return `${y}-${m}-${d}`;
  };

  let isScrubbing = false;
  const syncClockUI = () => {
    const st = dayNight.getState();
    const formatted = dayNight.formatClock();
    clockTime.textContent = `${formatted} ${st.tzLabel}`;
    topbarClock.textContent = `${st.dateIso} · ${formatted}`;
    phaseBadge.textContent = st.phaseLabel;
    const elevStr =
      st.sunElevationDeg >= 0
        ? `Sun +${Math.round(st.sunElevationDeg)}° ${st.sunCompass}`
        : `Sun ${Math.round(st.sunElevationDeg)}° ${st.sunCompass}`;
    sunMeta.textContent = `${elevStr} • ${st.skyDescription}`;
    const illumPct = Math.round(st.moonIllumination * 100);
    const moonAltStr =
      st.moonElevationDeg >= 0
        ? `+${Math.round(st.moonElevationDeg)}° ${st.moonCompass}`
        : 'Below horizon';
    moonMeta.textContent = `${st.moonPhaseIcon} ${st.moonPhaseName} (${illumPct}%) • ${moonAltStr}`;
    if (datePicker.value !== st.dateIso) {
      datePicker.value = st.dateIso;
    }
    const todayIso = getTodayIso();
    datePresets.querySelectorAll<HTMLButtonElement>('button[data-date]').forEach((b) => {
      const target = b.dataset.date === 'today' ? todayIso : b.dataset.date;
      b.classList.toggle('active', target === st.dateIso);
    });
    if (!isScrubbing) {
      timeSlider.value = st.hour.toFixed(2);
    }
    scheduleStillRender();
  };

  syncPlayUI();
  syncClockUI();

  btnMode.addEventListener('click', (e) => {
    e.stopPropagation();
    fps.toggleFlyMode();
  });

  const onTogglePlay = (e: Event) => {
    e.stopPropagation();
    dayNight.togglePause();
    syncPlayUI();
  };
  btnPlayPause.addEventListener('click', onTogglePlay);
  btnTopPlay.addEventListener('click', onTogglePlay);

  datePicker.addEventListener('click', (e) => e.stopPropagation());
  datePicker.addEventListener('change', () => {
    if (datePicker.value) {
      dayNight.setDate(datePicker.value, true);
      syncClockUI();
    }
  });

  datePresets.querySelectorAll<HTMLButtonElement>('button[data-date]').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const raw = btn.dataset.date || 'today';
      const targetDate = raw === 'today' ? getTodayIso() : raw;
      dayNight.setDate(targetDate, false);
      if (btn.dataset.hour) {
        const hr = parseFloat(btn.dataset.hour);
        if (Number.isFinite(hr)) {
          dayNight.setHour(hr, true);
          syncClockUI();
          return;
        }
      }
      dayNight.setDate(targetDate, true);
      syncClockUI();
    });
  });

  timeSlider.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    isScrubbing = true;
  });
  window.addEventListener('pointerup', () => {
    if (isScrubbing) {
      isScrubbing = false;
      dayNight.setHour(parseFloat(timeSlider.value), true);
      syncClockUI();
    }
  });
  timeSlider.addEventListener('input', () => {
    dayNight.setHour(parseFloat(timeSlider.value), true);
    syncClockUI();
  });

  speedButtons.querySelectorAll<HTMLButtonElement>('button[data-speed]').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const spd = parseFloat(btn.dataset.speed || '1');
      dayNight.setSpeed(spd);
      speedButtons.querySelectorAll('button').forEach((b) => b.classList.toggle('active', b === btn));
    });
  });

  timePresets.querySelectorAll<HTMLButtonElement>('button[data-hour]').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const hr = parseFloat(btn.dataset.hour || '10.5');
      dayNight.setHour(hr, true);
      syncClockUI();
    });
  });

  const setHelpOpen = (open: boolean) => {
    helpModal.classList.toggle('hidden', !open);
  };
  btnHelp.addEventListener('click', (e) => {
    e.stopPropagation();
    setHelpOpen(helpModal.classList.contains('hidden'));
  });
  btnCloseHelp.addEventListener('click', () => setHelpOpen(false));
  helpModal.addEventListener('click', (e) => {
    if (e.target === helpModal) setHelpOpen(false);
  });

  // Keyboard shortcuts
  window.addEventListener('keydown', (e) => {
    if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
    if (e.code === 'KeyP') {
      dayNight.togglePause();
      syncPlayUI();
    } else if (e.code === 'KeyF') {
      fps.toggleFlyMode();
    } else if (e.code === 'KeyM' && music) {
      music.toggleMute();
    } else if (e.code === 'KeyH') {
      document.body.classList.toggle('hud-hidden');
    } else if (e.code === 'BracketLeft') {
      dayNight.setHour(dayNight.hour - 0.5, true);
      syncClockUI();
    } else if (e.code === 'BracketRight') {
      dayNight.setHour(dayNight.hour + 0.5, true);
      syncClockUI();
    } else if (e.code === 'Slash' && e.shiftKey) {
      setHelpOpen(helpModal.classList.contains('hidden'));
    } else if (e.code === 'Escape') {
      setHelpOpen(false);
    } else if (e.code.startsWith('Digit')) {
      const idx = parseInt(e.code.replace('Digit', ''), 10) - 1;
      if (idx >= 0 && idx < viewpoints.length) {
        setActiveViewpoint(idx);
      }
    }
  });

  const clock = new THREE.Clock();
  const animFwd = new THREE.Vector3();
  let uiAccum = 0;

  const updateCameraNearForAltitude = (): void => {
    const targetNear =
      camera.position.y > 25 ? Math.min(3.5, Math.max(0.15, (camera.position.y - 12) * 0.012)) : 0.15;
    if (Math.abs(camera.near - targetNear) > 0.02) {
      camera.near = targetNear;
      camera.updateProjectionMatrix();
    }
  };

  let stillRafPending = false;
  const renderSingleFrame = (): void => {
    updateCameraNearForAltitude();
    camera.getWorldDirection(animFwd);
    dayNight.update(0, camera.position, animFwd);
    composer.render();
  };
  if (stillMode) {
    scheduleStillRender = () => {
      if (stillRafPending) return;
      stillRafPending = true;
      requestAnimationFrame(() => {
        stillRafPending = false;
        renderSingleFrame();
      });
    };
  }

  // Debug / Automation API
  const camFwdTmp = new THREE.Vector3();
  window.__MALL_DEMO__ = {
    setDate: (dateIso: string) => {
      dayNight.setDate(dateIso, true);
      camera.getWorldDirection(camFwdTmp);
      dayNight.snapToCamera(camera.position, camFwdTmp);
      syncClockUI();
    },
    setHour: (h: number) => {
      dayNight.setHour(h, true);
      camera.getWorldDirection(camFwdTmp);
      dayNight.snapToCamera(camera.position, camFwdTmp);
      syncClockUI();
    },
    setPaused: (p: boolean) => {
      dayNight.paused = p;
      syncPlayUI();
    },
    goToViewpoint: (idx: number) => setActiveViewpoint(idx),
    setCamera: (pos: [number, number, number], target: [number, number, number], fov?: number) => {
      if (typeof fov === 'number' && Number.isFinite(fov)) {
        camera.fov = fov;
        camera.updateProjectionMatrix();
      }
      fps.setCameraPose(pos, target);
      camera.getWorldDirection(camFwdTmp);
      dayNight.snapToCamera(camera.position, camFwdTmp);
      scheduleStillRender();
    },
    setFlyMode: (fly: boolean) => fps.setFlyMode(fly),
    setHudHidden: (hidden: boolean) => document.body.classList.toggle('hud-hidden', hidden),
    setSettingsOpen,
    setGtaoEnabled: (enabled: boolean) => {
      gtaoPass.enabled = enabled;
      scheduleStillRender();
    },
    renderFrame: renderSingleFrame,
  };

  // Resize handling (updates aspect & adapts FOV for portrait mobile screens)
  window.addEventListener('resize', () => {
    const w = window.innerWidth;
    const h = window.innerHeight;
    const pr = Math.min(window.devicePixelRatio, maxDpr);
    camera.fov = w <= 768 ? 68 : 60;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setPixelRatio(pr);
    renderer.setSize(w, h);
    composer.setPixelRatio(pr);
    composer.setSize(w, h);
    bloomPass.resolution.set(w, h);
    scheduleStillRender();
  });

  // Fade out loading screen cleanly
  progressFill.style.width = '100%';
  loadingStatus.textContent = 'Ready.';
  if (params.get('instant') === '1' || stillMode) {
    loadingOverlay.style.display = 'none';
    enterPrompt.classList.remove('hidden');
  } else {
    loadingOverlay.addEventListener(
      'transitionend',
      () => {
        loadingOverlay.style.display = 'none';
      },
      { once: true },
    );
    requestAnimationFrame(() => {
      loadingOverlay.classList.add('fade-out');
      enterPrompt.classList.remove('hidden');
    });
  }

  function animate(): void {
    requestAnimationFrame(animate);
    const dt = Math.min(clock.getDelta(), 0.1);

    fps.update(dt);
    updateCameraNearForAltitude();
    camera.getWorldDirection(animFwd);
    dayNight.update(dt, camera.position, animFwd);

    uiAccum += dt;
    if (uiAccum >= 0.12) {
      uiAccum = 0;
      syncClockUI();
    }

    composer.render();
  }

  if (stillMode) {
    renderSingleFrame();
  } else {
    animate();
  }
}

bootstrap().catch((err) => {
  console.error('Failed to initialize Northwest Mall walkthrough:', err);
  const status = document.getElementById('loading-status');
  if (status) {
    status.textContent = `Error: ${err instanceof Error ? err.message : String(err)}`;
  }
});
