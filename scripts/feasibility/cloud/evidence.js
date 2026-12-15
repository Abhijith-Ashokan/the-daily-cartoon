// Test-only SHA-256 over the UTF-8 bytes of the actual player source.
// Hermes has no guaranteed Web Crypto provider. Cross-check against Node in CI.
export function uriDigest(text) {
  const binary = encodeURIComponent(text).replace(/%([0-9A-F]{2})/g,
    (_, hex) => String.fromCharCode(parseInt(hex, 16)));
  const bytes = Array.from(binary, c => c.charCodeAt(0));
  const bits = bytes.length * 8;
  if (bytes.length > 16384) throw new Error('Oversize fixture identifier');
  bytes.push(128);
  while (bytes.length % 64 !== 56) bytes.push(0);
  bytes.push(0, 0, 0, 0, 0, bits >>> 16, (bits >>> 8) & 255, bits & 255);
  const k = [
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2,
  ];
  const state = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
  const r = (x, n) => (x >>> n) | (x << (32 - n));
  for (let offset = 0; offset < bytes.length; offset += 64) {
    const w = new Uint32Array(64);
    for (let i = 0; i < 64; i++) w[i >> 2] = w[i >> 2] * 256 + bytes[offset + i];
    for (let i = 16; i < 64; i++) {
      const x = w[i - 15], y = w[i - 2];
      w[i] = w[i - 16] + (r(x, 7) ^ r(x, 18) ^ (x >>> 3)) +
        w[i - 7] + (r(y, 17) ^ r(y, 19) ^ (y >>> 10));
    }
    let [a,b,c,d,e,f,g,h] = state;
    for (let i = 0; i < 64; i++) {
      const t = h + (r(e, 6) ^ r(e, 11) ^ r(e, 25)) + ((e & f) ^ (~e & g)) + k[i] + w[i];
      const u = (r(a, 2) ^ r(a, 13) ^ r(a, 22)) + ((a & b) ^ (a & c) ^ (b & c));
      [a,b,c,d,e,f,g,h] = [(t + u) | 0,a,b,c,(d + t) | 0,e,f,g];
    }
    [a,b,c,d,e,f,g,h].forEach((v, i) => { state[i] = (state[i] + v) >>> 0; });
  }
  return state.map(x => x.toString(16).padStart(8, '0')).join('');
}

export function marker(text) {
  const match = /^tdc-fixture:([a-f0-9]{16}):(content:\/\/[^\s]+)$/.exec(text);
  return match && { nonce: match[1], uri: match[2] };
}

// Never log thrown objects, paths, provider messages or URIs.
export async function permissionProbe(source, filesystem) {
  try {
    const info = await filesystem.getInfoAsync(source.uri, { md5: true });
    if (info.exists && info.uri === source.uri && /^[a-f0-9]{32}$/.test(info.md5))
      return 'opened ' + info.md5;
    return 'inconclusive';
  } catch (error) {
    const message = String(error?.message ?? '');
    return /java\.lang\.SecurityException\b|\bPermission Denial: (opening|reading|requires)\b/.test(message)
      ? 'android_denied' : 'inconclusive';
  }
}

export function event(source, detail) {
  if (source?.uri && source.useCaching === false && typeof global.nativeLoggingHook === 'function')
    global.nativeLoggingHook('TDCPlayer ' + global.__tdcRun + ' ' + uriDigest(source.uri) + ' ' + detail, 2);
}

export function position(source, player, step) {
  const ms = Math.round(player.currentTime * 1000);
  event(source, step + ' ' + ms + ' ' + (player.playing ? 'moving' : 'paused'));
}
