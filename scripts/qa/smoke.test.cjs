// Exercise the real TSX with lightweight stand-ins. No native focus engine or decoder.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const React = require('react');
const { act, createElement: h } = React;
const { JSDOM } = require('jsdom');
const dom = new JSDOM('<div id="root"></div>');
global.window = dom.window;
global.document = dom.window.document;
global.IS_REACT_ACT_ENVIRONMENT = true;
const { createRoot } = require('react-dom/client');
const appPath = path.resolve(__dirname, '../../tv-app');

function mount(t, empty = false, os = 'ios') {
  const remote = {};
  const listeners = {};
  const player = {
    status: 'readyToPlay', playing: false, duration: 18, currentTime: 0,
    play() { this.playing = true; listeners.playingChange?.({ isPlaying: true }); },
    pause() { this.playing = false; listeners.playingChange?.({ isPlaying: false }); },
  };
  const modules = {
    react: React,
    'react/jsx-runtime': require('react/jsx-runtime'),
    '../app.json': require('../../tv-app/app.json'),
    'react-native': {
      Platform: { isTV: true, OS: os }, useWindowDimensions: () => ({ width: 960, height: 540 }),
      View: 'div', Text: 'span', Image: () => null,
      Pressable: props => h('button', {
        onClick: props.onPress, onFocus: props.onFocus, onBlur: props.onBlur,
        'data-preferred': props.hasTVPreferredFocus, style: { backgroundColor: props.style.backgroundColor },
      }, props.children),
      useTVEventHandler(fn) { remote.send = fn; },
      BackHandler: {
        addEventListener(name, fn) {
          remote[name] = fn;
          return { remove() { delete remote[name]; } };
        },
      },
    },
    'expo-video': {
      VideoView: () => null,
      useVideoPlayer(video, setup) {
        React.useState(() => { player.video = video; player.currentTime = 0; setup(player); });
        return player;
      },
    },
    expo: {
      useEvent(target, key, initial) {
        const [value, update] = React.useState(initial);
        listeners[key] = update;
        return value;
      },
      useEventListener(target, key, fn) { listeners[key] = fn; },
    },
  };
  // Only compile this app's local modules. Asset paths serve as opaque Metro IDs.
  function load(id) {
    if (modules[id]) return modules[id];
    if (/\.(mp4|jpg)$/.test(id)) return id;
    assert.match(id, /^\.\/\w+$/);
    const base = path.join(appPath, 'src', id);
    const fileName = fs.existsSync(base + '.ts') ? base + '.ts' : base + '.tsx';
    const result = ts.transpileModule(fs.readFileSync(fileName, 'utf8'), {
      fileName, reportDiagnostics: true,
      compilerOptions: { jsx: ts.JsxEmit.ReactJSX, target: ts.ScriptTarget.ES2022,
        module: ts.ModuleKind.CommonJS },
    });
    assert.deepEqual(result.diagnostics, []);
    const exports = {};
    const evaluate = new Function('require', 'exports', '__DEV__', 'process', result.outputText);
    evaluate(load, exports, false, { env: { EXPO_PUBLIC_EMPTY_LINEUP: empty ? '1' : '0' } });
    return modules[id] = exports;
  }
  const root = createRoot(document.getElementById('root'));
  t.after(() => act(() => root.unmount()));
  act(() => root.render(h(load('./App').default)));
  const buttons = () => [...document.querySelectorAll('button')];
  const button = name => buttons().find(b => b.textContent === name);
  const press = name => act(() => button(name).click());
  return { buttons, button, press, remote, listeners, player };
}

test('mock home, focus styling, select, media key, seek, Back and separate resume points', t => {
  const { buttons, button, press, player, remote } = mount(t);
  const [first, second] = buttons();
  assert.equal(buttons().length, 2);
  assert.equal(first.dataset.preferred, 'true');
  act(() => second.focus());
  assert.notEqual(first.style.backgroundColor, second.style.backgroundColor);
  press('Moonlight Express');
  assert.match(player.video, /night.mp4$/);
  assert.equal(player.playing, true);
  press('Pause');
  assert.equal(player.playing, false);
  press('Play');
  assert.equal(player.playing, true);
  act(() => remote.send({ eventType: 'playPause', eventKeyAction: 0 }));
  act(() => remote.send({ eventType: 'playPause', eventKeyAction: 1 }));
  assert.equal(player.playing, false);
  press('+5 s');
  assert.equal(player.currentTime, 5);
  act(() => { assert.equal(remote.hardwareBackPress(), true); });
  assert.equal(remote.hardwareBackPress, undefined);
  assert.equal(button('Moonlight Express').dataset.preferred, 'true');
  press('Sunset Sail');
  assert.equal(player.currentTime, 0);
  press('Back');
  press('Moonlight Express');
  assert.equal(player.currentTime, 5);
});

test('Android media key leaves the toggle to the native media session', t => {
  const { press, player, remote } = mount(t, false, 'android');
  press('Sunset Sail');
  act(() => remote.send({ eventType: 'playPause', eventKeyAction: 1 }));
  assert.equal(player.playing, true);
  press('Pause');
  assert.equal(player.playing, false);
});

test('Apple TV media key toggles once on release, including release-only TV taps', t => {
  const { press, player, remote } = mount(t);
  press('Sunset Sail');
  const send = eventKeyAction => act(() => remote.send({ eventType: 'playPause', eventKeyAction }));
  send(1);
  assert.equal(player.playing, false);
  send('0');
  assert.equal(player.playing, false);
  send('1');
  assert.equal(player.playing, true);
  send(undefined);
  assert.equal(player.playing, false);
});

test('mock end event allows immediate replay and restart', t => {
  const { press, player, listeners } = mount(t);
  press('Sunset Sail');
  player.currentTime = 18;
  player.playing = false;
  act(() => listeners.playToEnd());
  act(() => listeners.statusChange({ status: 'idle' }));
  assert.ok(document.body.textContent.includes('Replay'));
  press('Replay');
  act(() => listeners.statusChange({ status: 'readyToPlay' }));
  assert.equal(player.currentTime, 0);
  assert.equal(player.playing, true);
  press('+5 s');
  press('Restart');
  assert.equal(player.currentTime, 0);
});

test('mock playback error is distinct from empty and permits exit', t => {
  const { press, player, button, listeners } = mount(t);
  player.status = 'loading';
  press('Sunset Sail');
  act(() => listeners.statusChange({ status: 'error' }));
  assert.equal(button('Back').dataset.preferred, 'true');
  assert.match(document.body.textContent, /Playback failed/);
  assert.equal(player.playing, false);
  press('Back');
  assert.match(document.body.textContent, /Sunset Sail/);
});

test('empty configuration renders no programmes or controls', t => {
  const { buttons } = mount(t, true);
  assert.equal(buttons().length, 0);
  assert.match(document.body.textContent, /No programmes today/);
});

test('mock readiness starts once, buffering never restarts a paused video', t => {
  const { press, player, listeners } = mount(t);
  player.status = 'loading';
  press('Sunset Sail');
  assert.equal(player.playing, false);
  act(() => listeners.statusChange({ status: 'readyToPlay' }));
  assert.equal(player.playing, true);
  press('Pause');
  press('+5 s');
  act(() => listeners.statusChange({ status: 'loading' }));
  act(() => listeners.statusChange({ status: 'readyToPlay' }));
  assert.equal(player.playing, false);
  assert.equal(player.currentTime, 5);
});
