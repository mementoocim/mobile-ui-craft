import { Pressable, StyleSheet, Text } from 'react-native';
import { colors, radius, space, type } from '../theme';

type Props = {
  label: string;
  hint?: string;
  kind?: 'primary' | 'secondary';
  onPress: () => void;
};

export function Button({ label, hint, kind = 'primary', onPress }: Props) {
  const primary = kind === 'primary';
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={hint ?? label}
      onPress={onPress}
      style={({ pressed }) => [styles.base, primary ? styles.primary : styles.secondary, pressed && styles.pressed]}
    >
      <Text style={[type.strong, { color: primary ? colors.onAccent : colors.accent }]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    minHeight: 48,
    paddingHorizontal: space.md,
    borderRadius: radius.control,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1,
  },
  primary: { backgroundColor: colors.accent, borderColor: colors.accent },
  secondary: { backgroundColor: colors.background, borderColor: colors.control },
  pressed: { opacity: 0.75 },
});
