import { useState, type ReactNode } from 'react';
import { Pressable, Text } from 'react-native';

export const colors = {
  ink: '#10142F', panel: '#252C52', paper: '#FFF9EC', highlight: '#FFDC61',
};

type Props = {
  preferred?: boolean;
  onPress: () => void;
  unit: number;
  children?: ReactNode;
  label: string;
};

// Leave directional movement to each TV's native focus engine. Request initial focus
// once so updates to the controls cannot keep dragging focus back to the centre.
export function FocusButton({ preferred, onPress, label, unit, children }: Props) {
  const [focused, setFocused] = useState(false);
  const [initial, setInitial] = useState(preferred === true);
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      hasTVPreferredFocus={initial}
      onFocus={() => { setFocused(true); setInitial(false); }}
      onBlur={() => setFocused(false)}
      onPress={onPress}
      style={{
        borderWidth: 5 * unit,
        borderRadius: 18 * unit,
        borderColor: focused ? colors.highlight : colors.panel,
        backgroundColor: focused ? colors.highlight : colors.panel,
        overflow: 'hidden',
        transform: [{ scale: focused ? 1.04 : 1 }],
      }}
    >
      {children}
      <Text style={{
        fontSize: 21 * unit, fontWeight: '800', textAlign: 'center',
        color: focused ? colors.ink : colors.paper,
        minWidth: 103 * unit, paddingHorizontal: 12 * unit, paddingVertical: 9 * unit,
      }}>{label}</Text>
    </Pressable>
  );
}
