// A small structural subset of expo-video, also usable with a deterministic test player.
type Transport = {
  readonly playing: boolean;
  readonly duration: number;
  currentTime: number;
  play(): void;
  pause(): void;
};

export function resumePoint(position: number, duration: number): number {
  return Number.isFinite(position) && Number.isFinite(duration) &&
    position > 0 && position < duration ? position : 0;
}

export function start(player: Transport, saved: number) {
  player.currentTime = resumePoint(saved, player.duration);
  player.play();
}

export function toggle(player: Transport, ended: boolean) {
  if (ended) start(player, 0);
  else if (player.playing) player.pause();
  else player.play();
}

export function seek(player: Transport, delta: number) {
  if (!Number.isFinite(player.duration) || player.duration <= 0 ||
      !Number.isFinite(player.currentTime) || !Number.isFinite(delta)) return;
  player.currentTime = Math.max(0, Math.min(player.duration, player.currentTime + delta));
}

export function leave(player: Transport, ended: boolean, started: boolean, saved: number) {
  player.pause();
  if (!started) return saved;
  return ended ? 0 : resumePoint(player.currentTime, player.duration);
}
