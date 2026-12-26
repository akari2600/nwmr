import * as THREE from 'three';
import { MeshBVH, acceleratedRaycast } from 'three-mesh-bvh';

// Patch Three.js Mesh raycasting with BVH acceleration for instant collision checks
THREE.Mesh.prototype.raycast = acceleratedRaycast;

export interface Viewpoint {
  id: string;
  label: string;
  subtitle: string;
  position: [number, number, number];
  lookAt: [number, number, number];
  flyMode?: boolean;
}

export const VIEWPOINTS: Viewpoint[] = [
  {
    id: 'aerial-approach',
    label: 'Aerial Approach',
    subtitle: '2× Mall Height • Glide straight into Center Court',
    position: [-28, 28, 56],
    lookAt: [0, 3.0, -4.57],
  },
  {
    id: 'inside-court',
    label: 'Center Court',
    subtitle: 'Center Court • Food Court & Palais Royal',
    position: [-9.75, 1.95, -3.05],
    lookAt: [0.6, 4.3, -4.78],
  },
  {
    id: 'food-court',
    label: 'Food Court',
    subtitle: 'Northeast Dining Room • Circular Rotunda Skylight',
    position: [-1.26, 1.52, -31.15],
    lookAt: [0.84, 3.85, -38.53],
  },
  {
    id: 'entrance-a',
    label: 'Entrance A',
    subtitle: 'Northeast Food Court Portal • Trees & Canopy',
    position: [-8.43, 1.58, -89.92],
    lookAt: [0.15, 3.99, -75.9],
  },
  {
    id: 'entrance-b',
    label: 'Entrance B',
    subtitle: 'South Concourse Portal • Directory & Gallery',
    position: [77.57, 1.45, 67.06],
    lookAt: [79.4, 3.17, 55.47],
  },
  {
    id: 'foleys-walk',
    label: "Foley's Walk",
    subtitle: 'Southeast Arcade • 136 ft Vaulted Colonnade',
    position: [74.5, 1.95, 0.3],
    lookAt: [110.0, 4.2, 0.3],
  },
  {
    id: 'west-clerestory',
    label: 'West Clerestory',
    subtitle: 'West Court 2 • 20.25 ft Clerestory Hall & Pendant Lattice',
    position: [-21.95, 1.72, -4.57],
    lookAt: [-45.11, 3.72, -4.57],
  },
  {
    id: 'east-skylights',
    label: 'East Skylights',
    subtitle: 'East Court 6 • 16.25 ft Twin Strip Skylights & Stepped Bulkheads',
    position: [48.16, 1.72, -1.52],
    lookAt: [34.14, 3.60, -3.96],
  },
  {
    id: 'south-plaza',
    label: 'Palais Royal',
    subtitle: 'Southwest Plaza • Facing Hempstead Rd',
    position: [-24, 1.72, 92],
    lookAt: [0, 7.2, 16],
  },
  {
    id: 'court-roof',
    label: 'Court Skylight',
    subtitle: 'Roof Deck • 40×40 ft Barrel Vault',
    position: [-20, 10.25, 16],
    lookAt: [0, 11.2, -4.6],
  },
];

export function rotatePlanToWorld(
  p: [number, number, number],
  bearingDeg: number,
): [number, number, number] {
  if (Math.abs(bearingDeg) < 1e-6) return [p[0], p[1], p[2]];
  const rad = THREE.MathUtils.degToRad(bearingDeg);
  const c = Math.cos(rad);
  const s = Math.sin(rad);
  return [p[0] * c - p[2] * s, p[1], p[0] * s + p[2] * c];
}

export function getRotatedViewpoints(bearingDeg: number): Viewpoint[] {
  const rotated = VIEWPOINTS.map((vp) => ({
    ...vp,
    position: rotatePlanToWorld(vp.position, bearingDeg),
    lookAt: rotatePlanToWorld(vp.lookAt, bearingDeg),
  }));
  rotated.push({
    id: 'site-overview',
    label: 'Site Plot',
    subtitle: '9500 Hempstead Rd • True North Up (W 18th St, I-610 & Hempstead Rd)',
    position: [0, 390, 410],
    lookAt: [0, 0, -15],
    flyMode: true,
  });
  return rotated;
}

export class FPSController {
  public readonly camera: THREE.PerspectiveCamera;
  public flyMode = true;
  public isLocked = false;

  private readonly domElement: HTMLElement;
  private readonly colliders: THREE.Mesh[] = [];
  private colliderRoot: THREE.Object3D | null = null;
  private bvhBuilt = false;
  private readonly raycaster = new THREE.Raycaster();

  private yaw = 0;
  private pitch = 0;
  private readonly velocity = new THREE.Vector3();
  private readonly keys = new Set<string>();

  // Analog touch input state (set by mobile HUD joystick & buttons)
  private touchMoveX = 0; // -1..1 (left/right)
  private touchMoveY = 0; // -1..1 (back/forward)
  private touchMoveUp = 0; // -1..1 (down/up)
  private touchSprint = false;
  private lookTouchId: number | null = null;
  private lastLookTouchX = 0;
  private lastLookTouchY = 0;

  private isGrounded = true;
  private headBobPhase = 0;
  private readonly standEyeHeight = 1.72;
  private readonly crouchEyeHeight = 1.12;
  private currentEyeHeight = 1.72;
  private readonly playerRadius = 0.55;

  // Mouse drag-to-look fallback when pointer isn't locked
  private isDragging = false;
  private lastDragX = 0;
  private lastDragY = 0;

  private readonly forward = new THREE.Vector3();
  private readonly right = new THREE.Vector3();
  private readonly wishDir = new THREE.Vector3();
  private readonly probeDir = new THREE.Vector3();
  private readonly probeOrigin = new THREE.Vector3();
  private readonly euler = new THREE.Euler(0, 0, 0, 'YXZ');

  private onLockChangeCb?: (locked: boolean) => void;
  private onModeChangeCb?: (flyMode: boolean) => void;

  constructor(camera: THREE.PerspectiveCamera, domElement: HTMLElement) {
    this.camera = camera;
    this.domElement = domElement;
    this.raycaster.firstHitOnly = true;
    this.bindEvents();
  }

  public onLockChange(cb: (locked: boolean) => void): void {
    this.onLockChangeCb = cb;
  }

  public onModeChange(cb: (flyMode: boolean) => void): void {
    this.onModeChangeCb = cb;
  }

  public setTouchMove(rightAxis: number, forwardAxis: number): void {
    this.touchMoveX = THREE.MathUtils.clamp(rightAxis, -1, 1);
    this.touchMoveY = THREE.MathUtils.clamp(forwardAxis, -1, 1);
  }

  public setTouchVertical(upAxis: number): void {
    this.touchMoveUp = THREE.MathUtils.clamp(upAxis, -1, 1);
  }

  public setTouchSprint(enabled: boolean): void {
    this.touchSprint = enabled;
  }

  public registerColliders(root: THREE.Object3D): void {
    this.colliderRoot = root;
    this.bvhBuilt = false;
    this.colliders.length = 0;
    if (!this.flyMode) {
      this.ensureBVHBuilt();
    }
  }

  private ensureBVHBuilt(): void {
    if (this.bvhBuilt || !this.colliderRoot) return;
    this.bvhBuilt = true;
    this.colliders.length = 0;
    this.colliderRoot.traverse((obj) => {
      if (!(obj instanceof THREE.Mesh)) return;
      if (
        obj.name.includes('Hex fasteners') ||
        obj.name.includes('Mall_Fasteners') ||
        obj.name.includes('Individual lights') ||
        obj.name.includes('Mall_Glazing') ||
        obj.name.startsWith('Sign_') ||
        obj.name.includes('Mall_Signage')
      ) {
        return;
      }
      const geo = obj.geometry;
      if (!geo || !geo.attributes.position) return;
      if (!geo.boundsTree) {
        geo.boundsTree = new MeshBVH(geo);
      }
      this.colliders.push(obj);
    });
  }

  public requestPointerLock(): void {
    if (document.pointerLockElement !== this.domElement) {
      this.domElement.requestPointerLock?.();
    }
  }

  public setFlyMode(enabled: boolean): void {
    this.flyMode = enabled;
    if (!enabled) {
      this.ensureBVHBuilt();
    }
    this.velocity.set(0, 0, 0);
    this.onModeChangeCb?.(this.flyMode);
  }

  public toggleFlyMode(): boolean {
    this.setFlyMode(!this.flyMode);
    return this.flyMode;
  }

  public setCameraPose(position: [number, number, number], lookAt: [number, number, number]): void {
    this.camera.position.set(position[0], position[1], position[2]);
    const target = new THREE.Vector3(lookAt[0], lookAt[1], lookAt[2]);
    const dir = target.sub(this.camera.position).normalize();
    this.yaw = Math.atan2(-dir.x, -dir.z);
    this.pitch = Math.asin(THREE.MathUtils.clamp(dir.y, -0.98, 0.98));
    this.applyCameraRotation();
    this.velocity.set(0, 0, 0);
  }

  public teleportTo(vp: Viewpoint): void {
    this.setCameraPose(vp.position, vp.lookAt);
    this.isGrounded = !this.flyMode;
    if (typeof vp.flyMode === 'boolean' && vp.flyMode !== this.flyMode) {
      this.setFlyMode(vp.flyMode);
    }
  }

  private bindEvents(): void {
    document.addEventListener('pointerlockchange', () => {
      this.isLocked = document.pointerLockElement === this.domElement;
      document.body.classList.toggle('pointer-locked', this.isLocked);
      this.onLockChangeCb?.(this.isLocked);
    });

    document.addEventListener('mousemove', (e) => {
      if (this.isLocked) {
        const sens = 0.0021;
        this.yaw -= e.movementX * sens;
        this.pitch = THREE.MathUtils.clamp(this.pitch - e.movementY * sens, -Math.PI * 0.495, Math.PI * 0.495);
        this.applyCameraRotation();
      } else if (this.isDragging) {
        const dx = e.clientX - this.lastDragX;
        const dy = e.clientY - this.lastDragY;
        this.lastDragX = e.clientX;
        this.lastDragY = e.clientY;
        const sens = 0.0032;
        this.yaw -= dx * sens;
        this.pitch = THREE.MathUtils.clamp(this.pitch - dy * sens, -Math.PI * 0.495, Math.PI * 0.495);
        this.applyCameraRotation();
      }
    });

    // Mouse drag & click-to-lock (desktop only — touch uses dedicated multi-touch handlers below)
    let downX = 0;
    let downY = 0;
    this.domElement.addEventListener('pointerdown', (e) => {
      if (e.pointerType === 'touch') return;
      if (e.button !== 0) return;
      this.isDragging = true;
      this.lastDragX = e.clientX;
      this.lastDragY = e.clientY;
      downX = e.clientX;
      downY = e.clientY;
    });

    this.domElement.addEventListener('pointerup', (e) => {
      if (e.pointerType === 'touch') return;
      this.isDragging = false;
      const moved = Math.hypot(e.clientX - downX, e.clientY - downY);
      if (moved < 5 && !this.isLocked && e.button === 0) {
        this.requestPointerLock();
      }
    });

    window.addEventListener('mouseup', () => {
      this.isDragging = false;
    });

    // Multi-touch viewport look (drag anywhere on canvas to look around while left thumb uses joystick)
    this.domElement.addEventListener(
      'touchstart',
      (e) => {
        if (this.lookTouchId !== null) return;
        const t = e.changedTouches[0];
        if (!t) return;
        this.lookTouchId = t.identifier;
        this.lastLookTouchX = t.clientX;
        this.lastLookTouchY = t.clientY;
      },
      { passive: true },
    );

    this.domElement.addEventListener(
      'touchmove',
      (e) => {
        if (this.lookTouchId === null) return;
        for (let i = 0; i < e.changedTouches.length; i++) {
          const t = e.changedTouches[i];
          if (t.identifier === this.lookTouchId) {
            const dx = t.clientX - this.lastLookTouchX;
            const dy = t.clientY - this.lastLookTouchY;
            this.lastLookTouchX = t.clientX;
            this.lastLookTouchY = t.clientY;
            const sens = 0.0042;
            this.yaw -= dx * sens;
            this.pitch = THREE.MathUtils.clamp(this.pitch - dy * sens, -Math.PI * 0.495, Math.PI * 0.495);
            this.applyCameraRotation();
            e.preventDefault();
            break;
          }
        }
      },
      { passive: false },
    );

    const endLookTouch = (e: TouchEvent) => {
      if (this.lookTouchId === null) return;
      for (let i = 0; i < e.changedTouches.length; i++) {
        if (e.changedTouches[i].identifier === this.lookTouchId) {
          this.lookTouchId = null;
          break;
        }
      }
    };
    this.domElement.addEventListener('touchend', endLookTouch, { passive: true });
    this.domElement.addEventListener('touchcancel', endLookTouch, { passive: true });

    window.addEventListener('keydown', (e) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      this.keys.add(e.code);
    });

    window.addEventListener('keyup', (e) => {
      this.keys.delete(e.code);
    });

    window.addEventListener('blur', () => {
      this.keys.clear();
      this.isDragging = false;
      this.lookTouchId = null;
      this.touchMoveX = 0;
      this.touchMoveY = 0;
      this.touchMoveUp = 0;
    });
  }

  private applyCameraRotation(): void {
    this.euler.set(this.pitch, this.yaw, 0, 'YXZ');
    this.camera.quaternion.setFromEuler(this.euler);
  }

  public update(dt: number): void {
    const step = Math.min(dt, 0.05);
    const sprinting = this.keys.has('ShiftLeft') || this.keys.has('ShiftRight') || this.touchSprint;
    const crouching = this.keys.has('KeyC') || this.keys.has('ControlLeft') || this.touchMoveUp < -0.5;

    const keyF =
      (this.keys.has('KeyW') || this.keys.has('ArrowUp') ? 1 : 0) -
      (this.keys.has('KeyS') || this.keys.has('ArrowDown') ? 1 : 0);
    const keyR =
      (this.keys.has('KeyD') || this.keys.has('ArrowRight') ? 1 : 0) -
      (this.keys.has('KeyA') || this.keys.has('ArrowLeft') ? 1 : 0);

    const moveF = THREE.MathUtils.clamp(keyF + this.touchMoveY, -1, 1);
    const moveR = THREE.MathUtils.clamp(keyR + this.touchMoveX, -1, 1);

    if (this.flyMode) {
      this.updateFly(step, moveF, moveR, sprinting, crouching);
    } else {
      this.updateWalk(step, moveF, moveR, sprinting, crouching);
    }
  }

  private updateFly(dt: number, moveF: number, moveR: number, sprinting: boolean, crouching: boolean): void {
    const keyU = (this.keys.has('Space') ? 1 : 0) - (crouching && this.touchMoveUp >= 0 ? 1 : 0);
    const moveU = THREE.MathUtils.clamp(keyU + this.touchMoveUp, -1, 1);
    const speed = sprinting ? 48.0 : 16.0;

    this.camera.getWorldDirection(this.forward);
    this.right.crossVectors(this.forward, THREE.Object3D.DEFAULT_UP).normalize();

    this.wishDir.set(0, 0, 0);
    this.wishDir.addScaledVector(this.forward, moveF);
    this.wishDir.addScaledVector(this.right, moveR);
    this.wishDir.y += moveU;

    // Preserve analog joystick deflection (< 1.0) while capping diagonal magnitude at 1.0
    const mag = this.wishDir.length();
    if (mag > 1.0) {
      this.wishDir.divideScalar(mag);
    }
    this.wishDir.multiplyScalar(speed);

    const damping = 1 - Math.exp(-10 * dt);
    this.velocity.lerp(this.wishDir, damping);
    this.camera.position.addScaledVector(this.velocity, dt);

    if (this.camera.position.y < 0.6) {
      this.camera.position.y = 0.6;
    }
    this.clampSiteBounds();
  }

  private updateWalk(dt: number, moveF: number, moveR: number, sprinting: boolean, crouching: boolean): void {
    const targetEye = crouching ? this.crouchEyeHeight : this.standEyeHeight;
    this.currentEyeHeight += (targetEye - this.currentEyeHeight) * (1 - Math.exp(-12 * dt));

    const maxSpeed = crouching ? 2.6 : sprinting ? 14.5 : 5.2;

    this.forward.set(-Math.sin(this.yaw), 0, -Math.cos(this.yaw));
    this.right.set(Math.cos(this.yaw), 0, -Math.sin(this.yaw));

    this.wishDir.set(0, 0, 0);
    this.wishDir.addScaledVector(this.forward, moveF);
    this.wishDir.addScaledVector(this.right, moveR);
    const mag = this.wishDir.length();
    if (mag > 1.0) {
      this.wishDir.divideScalar(mag);
    }
    this.wishDir.multiplyScalar(maxSpeed);

    const accel = this.isGrounded ? 14 : 4;
    const blend = 1 - Math.exp(-accel * dt);
    this.velocity.x = THREE.MathUtils.lerp(this.velocity.x, this.wishDir.x, blend);
    this.velocity.z = THREE.MathUtils.lerp(this.velocity.z, this.wishDir.z, blend);

    // Jump (Space or touch Up button)
    if (this.isGrounded && (this.keys.has('Space') || this.touchMoveUp > 0.5)) {
      this.velocity.y = 5.4;
      this.isGrounded = false;
    }

    this.velocity.y -= 15.0 * dt;

    const dx = this.velocity.x * dt;
    const dz = this.velocity.z * dt;
    if (Math.hypot(dx, dz) > 0.0001) {
      this.moveHorizontalWithCollision(dx, dz);
    }

    const feetY = this.camera.position.y - this.currentEyeHeight;
    const nextFeetY = feetY + this.velocity.y * dt;
    const groundY = this.sampleGroundHeight(this.camera.position.x, feetY, this.camera.position.z);

    if (nextFeetY <= groundY) {
      this.camera.position.y = groundY + this.currentEyeHeight;
      this.velocity.y = 0;
      this.isGrounded = true;
    } else {
      this.camera.position.y = nextFeetY + this.currentEyeHeight;
      this.isGrounded = false;
    }

    const horizSpeed = Math.hypot(this.velocity.x, this.velocity.z);
    if (this.isGrounded && horizSpeed > 0.4) {
      const freq = sprinting ? 11.5 : 8.2;
      this.headBobPhase += dt * freq;
      const amp = Math.min(horizSpeed / 6.0, 1.0) * (sprinting ? 0.042 : 0.025);
      this.camera.position.y += Math.sin(this.headBobPhase) * amp;
    }

    this.clampSiteBounds();
  }

  private moveHorizontalWithCollision(dx: number, dz: number): void {
    const dist = Math.hypot(dx, dz);
    this.probeDir.set(dx / dist, 0, dz / dist);

    const feetY = this.camera.position.y - this.currentEyeHeight;
    const checkHeights = [feetY + 0.55, feetY + 1.35];
    let hitInfo: THREE.Intersection | null = null;

    if (this.colliders.length > 0) {
      for (const h of checkHeights) {
        this.probeOrigin.set(this.camera.position.x, h, this.camera.position.z);
        this.raycaster.set(this.probeOrigin, this.probeDir);
        this.raycaster.near = 0.01;
        this.raycaster.far = dist + this.playerRadius;
        const hits = this.raycaster.intersectObjects(this.colliders, false);
        if (hits.length > 0) {
          if (!hitInfo || hits[0].distance < hitInfo.distance) {
            hitInfo = hits[0];
          }
        }
      }
    }

    if (!hitInfo) {
      this.camera.position.x += dx;
      this.camera.position.z += dz;
      return;
    }

    if (hitInfo.face) {
      const n = hitInfo.face.normal.clone().transformDirection(hitInfo.object.matrixWorld);
      n.y = 0;
      if (n.lengthSq() > 0.001) {
        n.normalize();
        const moveVec = new THREE.Vector3(dx, 0, dz);
        const into = moveVec.dot(n);
        if (into < 0) {
          moveVec.addScaledVector(n, -into);
        }
        const sDist = moveVec.length();
        if (sDist > 0.0005) {
          this.probeDir.copy(moveVec).divideScalar(sDist);
          this.probeOrigin.set(this.camera.position.x, feetY + 0.9, this.camera.position.z);
          this.raycaster.set(this.probeOrigin, this.probeDir);
          this.raycaster.far = sDist + this.playerRadius;
          const slideHits = this.raycaster.intersectObjects(this.colliders, false);
          if (slideHits.length === 0) {
            this.camera.position.x += moveVec.x;
            this.camera.position.z += moveVec.z;
          }
        }
      }
    }
  }

  private sampleGroundHeight(x: number, feetY: number, z: number): number {
    if (this.colliders.length === 0) return 0;
    const startY = feetY + 0.55;
    this.probeOrigin.set(x, startY, z);
    this.probeDir.set(0, -1, 0);
    this.raycaster.set(this.probeOrigin, this.probeDir);
    this.raycaster.near = 0.01;
    this.raycaster.far = 35;

    const hits = this.raycaster.intersectObjects(this.colliders, false);
    if (hits.length > 0) {
      return hits[0].point.y;
    }
    return -0.03;
  }

  private clampSiteBounds(): void {
    this.camera.position.x = THREE.MathUtils.clamp(this.camera.position.x, -420, 420);
    this.camera.position.z = THREE.MathUtils.clamp(this.camera.position.z, -280, 280);
    this.camera.position.y = THREE.MathUtils.clamp(this.camera.position.y, -0.5, 180);
  }
}
