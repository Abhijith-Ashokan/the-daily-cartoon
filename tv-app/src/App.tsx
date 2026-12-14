import { useState } from 'react';
import { Image, Platform, Text, View, useWindowDimensions } from 'react-native';
import { expo } from '../app.json';
import { lineup, type Programme } from './fixtures';
import { FocusButton, colors } from './FocusButton';
import { Player } from './Player';

export default function App() {
  const { width, height } = useWindowDimensions();
  const unit = Math.min(width / 960, height / 540);
  const [selected, setSelected] = useState<Programme>();
  const [preferred, setPreferred] = useState(lineup[0]?.id);
  const [positions, setPositions] = useState<Record<string, number>>({});

  if (!Platform.isTV) {
    return <Text>This build requires a TV device.</Text>;
  }

  if (selected) {
    return (
      <Player
        item={selected}
        unit={unit}
        saved={positions[selected.id] ?? 0}
        onLeave={(position) => {
          setPositions(previous => ({ ...previous, [selected.id]: position }));
          setPreferred(selected.id);
          setSelected(undefined);
        }}
      />
    );
  }

  return (
    <View style={{ flex: 1, backgroundColor: colors.ink, alignItems: 'center', justifyContent: 'center' }}>
      <View style={{ gap: 30 * unit }}>
        <Text style={{ color: colors.paper, fontSize: 40 * unit, fontWeight: '900' }}>
          {expo.name}
        </Text>
        {lineup.length === 0 ? (
          <Text style={{ color: colors.paper, fontSize: 24 * unit }}>No programmes today.</Text>
        ) : (
          <View style={{ flexDirection: 'row', gap: 26 * unit }}>
            {lineup.map(item => (
              <FocusButton key={item.id} label={item.title} preferred={preferred === item.id}
                unit={unit} onPress={() => setSelected(item)}>
                <Image source={item.artwork} style={{ width: 384 * unit, aspectRatio: 16 / 9 }} />
              </FocusButton>
            ))}
          </View>
        )}
      </View>
    </View>
  );
}
