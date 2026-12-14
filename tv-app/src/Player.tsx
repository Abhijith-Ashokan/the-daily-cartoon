import { useCallback, useEffect, useRef, useState } from 'react';
import { BackHandler, Platform, Text, View, useTVEventHandler } from 'react-native';
import { useEvent, useEventListener } from 'expo';
import { useVideoPlayer, VideoView } from 'expo-video';
import type { Programme } from './fixtures';
import { colors, FocusButton } from './FocusButton';
import { leave, seek, start, toggle } from './playback';

type Props = {
  item: Programme;
  saved: number;
  unit: number;
  onLeave: (position: number) => void;
};

// Development-only probes for the synthetic clips. Never log URLs or device IDs.
function trace(event: string, value?: number | string | boolean) {
  if (__DEV__) console.debug('[TV probe]', event, value ?? '');
}

export function Player({ item, saved, unit, onLeave }: Props) {
  const player = useVideoPlayer(item.video, instance => {
    instance.timeUpdateEventInterval = 1;
  });
  const { status } = useEvent(player, 'statusChange', { status: player.status });
  const { isPlaying } = useEvent(player, 'playingChange', { isPlaying: player.playing });
  const [ended, setEnded] = useState(false);
  const started = useRef(false);
  const ready = status === 'readyToPlay';
  // Android reports idle immediately after playToEnd. Replay must stay available.
  const canControl = ready || (ended && status === 'idle');

  useEventListener(player, 'timeUpdate', ({ currentTime }) => trace('timeUpdate', currentTime));
  useEventListener(player, 'playToEnd', () => {
    trace('playToEnd');
    setEnded(true);
  });
  useEffect(() => {
    trace('status', status);
    if (ready && !started.current) {
      started.current = true;
      start(player, saved);
      trace('start', saved);
    }
  }, [player, ready, status, saved]);
  useEffect(() => { trace('playing', isPlaying); }, [isPlaying]);

  const back = useCallback(() => {
    const position = leave(player, ended, started.current, saved);
    trace('leave', position);
    onLeave(position);
    return true;
  }, [player, ended, saved, onLeave]);
  useEffect(() => {
    const subscription = BackHandler.addEventListener('hardwareBackPress', back);
    return () => subscription.remove();
  }, [back]);

  function playPause() {
    if (!canControl) return;
    toggle(player, ended);
    setEnded(false);
  }
  useTVEventHandler(({ eventType, eventKeyAction }) => {
    // Android's Expo Video media session already toggles the player.
    if (Platform.OS === 'android') return;
    // tvOS taps can arrive as release only. Native sends numbers despite the string type.
    if (eventType === 'playPause' && (eventKeyAction == null || String(eventKeyAction) === '1')) {
      playPause();
    }
  });

  function jump(delta: number) {
    seek(player, delta);
    trace('seek', player.currentTime);
    if (delta < 0) setEnded(false);
  }

  return (
    <View style={{ flex: 1, backgroundColor: '#000', alignItems: 'center' }}>
      <VideoView style={{ width: '100%', flex: 1 }} player={player}
        nativeControls={false} contentFit="contain" />
      <View style={{
        paddingBottom: 26 * unit, paddingTop: 10 * unit, gap: 14 * unit,
        flexDirection: 'row', alignItems: 'center',
      }}>
        {canControl ? (
          <>
            <FocusButton label="−5 s" unit={unit} onPress={() => jump(-5)} />
            <FocusButton label={ended ? 'Replay' : isPlaying ? 'Pause' : 'Play'}
              unit={unit} preferred onPress={playPause} />
            <FocusButton label="+5 s" unit={unit} onPress={() => jump(5)} />
            <FocusButton label="Restart" unit={unit} onPress={() => {
              start(player, 0);
              setEnded(false);
              trace('restart');
            }} />
          </>
        ) : (
          <Text style={{ fontSize: 20 * unit, color: colors.paper }}>
            {status === 'error' ? 'Playback failed. Go back and try again.' : 'Loading…'}
          </Text>
        )}
        <FocusButton key={status === 'error' ? 'error-back' : 'back'} label="Back"
          unit={unit} preferred={status === 'error'} onPress={back} />
      </View>
    </View>
  );
}
