import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { marker, uriDigest, position, permissionProbe, event } from './evidence.js';

for (const value of ['', 'abc', '😀/é', ...[55, 56, 64, 128, 512, 4096].map(n => 'x'.repeat(n))]) {
  assert.equal(uriDigest(value), createHash('sha256').update(value, 'utf8').digest('hex'));
}
const uri = 'content://fixture/Movies%2FSeed.mp4';
const nonce = '1234567890abcdef';
assert.deepEqual(marker('tdc-fixture:' + nonce + ':' + uri), { nonce, uri });
for (const value of [uri, 'tdc-fixture:' + uri, 'tdc-fixture:' + nonce + ':file:///fixture'])
  assert.equal(marker(value), null);
const source = { uri, useCaching: false };
const mock = result => ({ getInfoAsync: async (actual, options) => {
  assert.equal(actual, uri);
  assert.deepEqual(options, { md5: true });
  if (result instanceof Error) throw result;
  return result;
}});
const md5 = '1'.repeat(32);
assert.equal(await permissionProbe(source, mock({ uri, exists: true, md5 })), 'opened ' + md5);
assert.equal(await permissionProbe(source, mock({ uri: 'other', exists: true, md5 })), 'inconclusive');
for (const reason of ['Playback failed', 'FileNotFoundException', "isn't readable", 'timeout', 'EIO'])
  assert.equal(await permissionProbe(source, mock(new Error(reason))), 'inconclusive');
const failure = new Error('java.lang.SecurityException: Permission Denial: opening ' + uri);
assert.equal(await permissionProbe(source, mock(failure)), 'android_denied');
const output = [];
global.__tdcRun = nonce;
global.nativeLoggingHook = line => output.push(line);
event(source, 'source');
position(source, { currentTime: 1.25, playing: false }, 'before');
position(source, { currentTime: 6.25, playing: false }, 'after');
event(source, await permissionProbe(source, mock(failure)));
event({ uri, useCaching: true }, 'source');
assert.deepEqual(output, ['source', 'before 1250 paused', 'after 6250 paused', 'android_denied']
  .map(detail => 'TDCPlayer ' + nonce + ' ' + uriDigest(uri) + ' ' + detail));
assert.ok(output.every(line => !line.includes(uri)));
