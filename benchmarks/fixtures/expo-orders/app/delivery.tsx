import Ionicons from '@expo/vector-icons/Ionicons';
import { Linking, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Stop, useRoute } from '../data/route';
import { peso } from '../lib/format';
import { colors } from '../theme';

const DOTS = { delivered: '#22A06B', waiting: '#F5A524', missed: '#E5484D' };

export default function DeliveryScreen() {
  const { stops, score, distanceKm, collected, markDelivered, cancel } = useRoute();
  const next = stops.find((stop) => stop.status === 'waiting');

  return (
    <SafeAreaView style={styles.screen} edges={['top']}>
      <View style={styles.stats}>
        <View>
          <Text style={styles.statValue}>{score}%</Text>
          <Text style={styles.statLabel}>Route score</Text>
        </View>
        <View>
          <Text style={styles.statValue}>{distanceKm} km</Text>
          <Text style={styles.statLabel}>Distance today</Text>
        </View>
      </View>

      <ScrollView contentContainerStyle={styles.body}>
        {next && <Next stop={next} onDone={() => markDelivered(next)} onCancel={() => cancel(next)} />}

        <Text style={styles.heading}>All stops</Text>
        {stops.map((stop) => (
          <View key={stop.id} style={styles.stop}>
            <View style={[styles.dot, { backgroundColor: DOTS[stop.status] }]} />
            <View style={styles.stopText}>
              <Text style={styles.stopName}>{stop.customer}</Text>
              <Text style={styles.address}>{stop.address}</Text>
            </View>
            <Text style={styles.stopAmount}>PHP {stop.toCollect}</Text>
          </View>
        ))}
      </ScrollView>

      <View style={styles.cash}>
        <Text style={styles.cashLabel}>Cash on hand</Text>
        <Text style={styles.cashAmount}>{collected.toFixed(1)}</Text>
      </View>
    </SafeAreaView>
  );
}

function Next({ stop, onDone, onCancel }: { stop: Stop; onDone: () => void; onCancel: () => void }) {
  return (
    <View style={styles.next}>
      <View style={styles.nextTop}>
        <View style={styles.stopText}>
          <Text style={styles.nextLabel}>Next stop</Text>
          <Text style={styles.nextName}>{stop.customer}</Text>
          <Text style={styles.address}>{stop.address}</Text>
        </View>
        <Pressable
          style={styles.icon}
          onPress={() => Linking.openURL(`https://maps.google.com/?q=${encodeURIComponent(stop.address)}`)}
        >
          <Ionicons name="map-outline" size={18} color="#2563EB" />
        </Pressable>
        <Pressable style={styles.icon} onPress={() => Linking.openURL(`tel:${stop.phone.replace(/ /g, '')}`)}>
          <Ionicons name="call-outline" size={18} color="#2563EB" />
        </Pressable>
      </View>
      <View style={styles.collect}>
        <Text style={styles.collectLabel}>Collect</Text>
        <Text style={styles.collectAmount} numberOfLines={1}>
          {peso(stop.toCollect)}
        </Text>
      </View>
      <Pressable accessibilityRole="button" style={styles.cancel} onPress={onCancel}>
        <Text style={styles.cancelText}>Cancel delivery</Text>
      </Pressable>
      <Pressable accessibilityRole="button" style={styles.done} onPress={onDone}>
        <Text style={styles.doneText}>Mark delivered</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  stats: { flexDirection: 'row', gap: 32, paddingHorizontal: 20, paddingVertical: 16 },
  statValue: { fontSize: 36, fontWeight: '800', color: colors.text },
  statLabel: { fontSize: 14, color: colors.muted },
  body: { paddingHorizontal: 20 },
  next: { borderWidth: 1, borderColor: '#D4D9E2', borderRadius: 3, padding: 14, gap: 12 },
  nextTop: { flexDirection: 'row', gap: 10 },
  nextLabel: { fontSize: 13, color: colors.muted },
  nextName: { fontSize: 15, color: colors.text },
  icon: { width: 24, height: 24, alignItems: 'center', justifyContent: 'center' },
  collect: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  collectLabel: { fontSize: 15, color: colors.text },
  collectAmount: { width: 58, fontSize: 17, fontWeight: '700', color: colors.text },
  cancel: { minHeight: 52, borderRadius: 3, backgroundColor: '#2563EB', alignItems: 'center', justifyContent: 'center' },
  cancelText: { fontSize: 17, fontWeight: '700', color: '#FFFFFF' },
  done: { minHeight: 44, alignItems: 'center', justifyContent: 'center' },
  doneText: { fontSize: 14, color: colors.muted },
  heading: { fontSize: 18, fontWeight: '700', color: colors.text, marginTop: 24, marginBottom: 8 },
  stop: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 12, minHeight: 64 },
  dot: { width: 10, height: 10, borderRadius: 5 },
  stopText: { flex: 1, gap: 2 },
  stopName: { fontSize: 16, color: colors.text },
  address: { fontSize: 14, color: '#A9B0AA' },
  stopAmount: { fontSize: 15, color: colors.text },
  cash: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    height: 72,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    backgroundColor: colors.text,
  },
  cashLabel: { fontSize: 15, color: '#FFFFFF' },
  cashAmount: { fontSize: 20, fontWeight: '700', color: '#FFFFFF' },
});
