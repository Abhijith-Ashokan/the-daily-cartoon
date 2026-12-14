import { test } from 'node:test';
import assert from 'node:assert/strict';
import { leave, resumePoint, seek, start, toggle } from '../src/playback.ts';

function mockPlayer() {
  return {
    playing: false, duration: 18, currentTime: 0,
    play() { this.playing = true; },
    pause() { this.playing = false; },
  };
}

test('invalid, ended and out-of-range resume positions restart at zero', () => {
  for (const point of [NaN, Infinity, -1, 0, 18, 30]) assert.equal(resumePoint(point, 18), 0);
  assert.equal(resumePoint(1, NaN), 0);
  assert.equal(resumePoint(17.8, 18), 17.8);
});

test('start, pause and continue preserve the playhead', () => {
  const player = mockPlayer();
  start(player, 4.25);
  assert.equal(player.playing, true);
  toggle(player, false);
  assert.equal(player.playing, false);
  toggle(player, false);
  assert.equal(player.playing, true);
  assert.equal(player.currentTime, 4.25);
});

test('seeking while paused clamps both ends without starting playback', () => {
  const player = mockPlayer();
  seek(player, 5);
  assert.equal(player.currentTime, 5);
  seek(player, -10);
  assert.equal(player.currentTime, 0);
  seek(player, 100);
  assert.equal(player.currentTime, 18);
  assert.equal(player.playing, false);
});

test('unknown duration and invalid deltas do not corrupt position', () => {
  const player = mockPlayer();
  start(player, 8);
  seek(player, NaN);
  player.duration = 0;
  seek(player, -5);
  assert.equal(player.currentTime, 8);
});

test('Back pauses and a new player can resume, including after seek', () => {
  const player = mockPlayer();
  start(player, 3);
  seek(player, 5);
  const position = leave(player, false, true, 3);
  assert.equal(player.playing, false);
  const next = mockPlayer();
  start(next, position);
  assert.equal(next.currentTime, 8);
});

test('Back during loading preserves an earlier resume point', () => {
  assert.equal(leave(mockPlayer(), false, false, 6), 6);
});

test('end permits unlimited replays and leaves no stale resume mark', () => {
  const player = mockPlayer();
  for (let i = 0; i < 10; i++) {
    player.currentTime = 17.99;
    assert.equal(leave(player, true, true, 3), 0);
    toggle(player, true);
    assert.equal(player.playing, true);
    assert.equal(player.currentTime, 0);
  }
});
