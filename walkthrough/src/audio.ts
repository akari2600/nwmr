/**
 * Seamless gapless looping background music player using Web Audio API.
 * Decoding LAME-tagged MP3 via AudioContext.decodeAudioData strips encoder
 * priming/padding frames so AudioBufferSourceNode loops without any click or gap.
 */
export class LoopMusicPlayer {
  private readonly url: string;
  private ctx: AudioContext | null = null;
  private gainNode: GainNode | null = null;
  private buffer: AudioBuffer | null = null;
  private source: AudioBufferSourceNode | null = null;

  private volume = 0.15; // Default 15%
  private lastNonZeroVolume = 0.15;
  private muted = false;
  private isLoaded = false;
  private isPlaying = false;
  private loadPromise: Promise<void> | null = null;

  private onStateChangeCb?: (state: MusicState) => void;

  constructor(url: string, initialVolume = 0.15) {
    this.url = url;
    this.volume = Math.max(0, Math.min(1, initialVolume));
    this.lastNonZeroVolume = this.volume > 0 ? this.volume : 0.15;
    this.attachAutoUnlock();
  }

  public onStateChange(cb: (state: MusicState) => void): void {
    this.onStateChangeCb = cb;
    this.emitState();
  }

  public getState(): MusicState {
    return {
      volume: this.muted ? 0 : this.volume,
      muted: this.muted,
      playing: this.isPlaying,
      loaded: this.isLoaded,
      awaitingGesture: !this.isPlaying && !this.muted,
    };
  }

  public async preload(): Promise<void> {
    if (this.loadPromise) return this.loadPromise;
    this.loadPromise = (async () => {
      try {
        const res = await fetch(this.url);
        if (!res.ok) throw new Error(`HTTP ${res.status} loading ${this.url}`);
        const arrayBuf = await res.arrayBuffer();

        const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
        if (!this.ctx) {
          this.ctx = new AudioCtx();
          this.gainNode = this.ctx.createGain();
          this.gainNode.gain.value = 0;
          this.gainNode.connect(this.ctx.destination);
        }

        this.buffer = await this.ctx.decodeAudioData(arrayBuf);
        this.isLoaded = true;

        // If the browser already allows playback (unlocked context), start right away
        if (this.ctx.state === 'running' && !this.muted) {
          this.startLoop();
        }
        this.emitState();
      } catch (err) {
        console.warn('Background music failed to load:', err);
      }
    })();
    return this.loadPromise;
  }

  public async unlockAndPlay(): Promise<void> {
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!this.ctx) {
      this.ctx = new AudioCtx();
      this.gainNode = this.ctx.createGain();
      this.gainNode.gain.value = 0;
      this.gainNode.connect(this.ctx.destination);
    }

    if (this.ctx.state === 'suspended') {
      try {
        await this.ctx.resume();
      } catch {
        return;
      }
    }

    if (!this.isLoaded) {
      await this.preload();
    }

    if (this.buffer && !this.isPlaying) {
      this.startLoop();
    }
    this.applyGain(true);
    this.emitState();
  }

  public setVolume(vol: number): void {
    const clamped = Math.max(0, Math.min(1, vol));
    this.volume = clamped;
    if (clamped > 0.001) {
      this.lastNonZeroVolume = clamped;
      this.muted = false;
    } else {
      this.muted = true;
    }

    if (!this.muted && !this.isPlaying) {
      void this.unlockAndPlay();
    } else {
      this.applyGain(false);
      this.emitState();
    }
  }

  public toggleMute(): boolean {
    if (this.muted || this.volume <= 0.001) {
      this.muted = false;
      if (this.volume <= 0.001) {
        this.volume = this.lastNonZeroVolume || 0.15;
      }
      if (!this.isPlaying) {
        void this.unlockAndPlay();
      } else {
        this.applyGain(false);
      }
    } else {
      this.muted = true;
      this.applyGain(false);
    }
    this.emitState();
    return this.muted;
  }

  private startLoop(): void {
    if (!this.ctx || !this.gainNode || !this.buffer || this.isPlaying) return;
    const src = this.ctx.createBufferSource();
    src.buffer = this.buffer;
    src.loop = true;
    src.loopStart = 0;
    src.loopEnd = this.buffer.duration;
    src.connect(this.gainNode);
    src.start(0);
    this.source = src;
    this.isPlaying = true;
    this.applyGain(true);
  }

  private applyGain(fadeIn: boolean): void {
    if (!this.ctx || !this.gainNode) return;
    const target = this.muted ? 0 : this.volume;
    const now = this.ctx.currentTime;
    this.gainNode.gain.cancelScheduledValues(now);
    this.gainNode.gain.setTargetAtTime(target, now, fadeIn ? 0.25 : 0.04);
  }

  private attachAutoUnlock(): void {
    const onFirstGesture = () => {
      if (this.isPlaying && this.ctx?.state === 'running') {
        cleanup();
        return;
      }
      void this.unlockAndPlay().then(() => {
        if (this.ctx?.state === 'running') {
          cleanup();
        }
      });
    };

    const cleanup = () => {
      window.removeEventListener('pointerdown', onFirstGesture);
      window.removeEventListener('keydown', onFirstGesture);
    };

    window.addEventListener('pointerdown', onFirstGesture, { passive: true });
    window.addEventListener('keydown', onFirstGesture, { passive: true });
  }

  private emitState(): void {
    this.onStateChangeCb?.(this.getState());
  }

  public dispose(): void {
    try {
      this.source?.stop();
    } catch {
      // ignore
    }
    this.source?.disconnect();
    void this.ctx?.close();
  }
}

export interface MusicState {
  volume: number;
  muted: boolean;
  playing: boolean;
  loaded: boolean;
  awaitingGesture: boolean;
}
