import { useMemo, useState } from 'react';
import { ActivityIndicator, FlatList, Linking, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Button } from '../components/Button';
import { Order, Status, useOrders } from '../data/orders';
import { clock, peso } from '../lib/format';
import { colors, radius, space, type } from '../theme';

type Filter = Status | 'all';
const FILTERS: { value: Filter; label: string }[] = [
  { value: 'to-pack', label: 'To pack' },
  { value: 'packed', label: 'Packed' },
  { value: 'all', label: 'All' },
];

export default function OrdersScreen() {
  const { state, orders, reload, setStatus } = useOrders();
  const [filter, setFilter] = useState<Filter>('to-pack');
  const [words, setWords] = useState('');
  const [open, setOpen] = useState<string | null>(null);
  const [changed, setChanged] = useState<{ order: Order; to: Status } | null>(null);

  const shown = useMemo(() => {
    const wanted = words.trim().toLowerCase();
    return orders.filter(
      (order) =>
        (filter === 'all' || order.status === filter) &&
        (!wanted || order.customer.toLowerCase().includes(wanted) || order.id.toLowerCase().includes(wanted)),
    );
  }, [orders, filter, words]);

  const count = (value: Filter) => orders.filter((order) => value === 'all' || order.status === value).length;

  const change = (order: Order, to: Status) => {
    setStatus(order.id, to);
    setChanged({ order, to });
  };

  return (
    <SafeAreaView style={styles.screen} edges={['top']}>
      <View style={styles.header}>
        <Text style={styles.title} accessibilityRole="header">
          Orders
        </Text>
        <Text style={styles.date}>Tuesday, December 22</Text>
        <TextInput
          value={words}
          onChangeText={setWords}
          placeholder="Search name or order number"
          placeholderTextColor={colors.muted}
          accessibilityLabel="Search orders"
          style={styles.search}
        />
        <View style={styles.filters} accessibilityRole="tablist">
          {FILTERS.map(({ value, label }) => (
            <Pressable
              key={value}
              accessibilityRole="tab"
              accessibilityState={{ selected: filter === value }}
              onPress={() => setFilter(value)}
              style={[styles.filter, filter === value && styles.filterOn]}
            >
              <Text style={[styles.filterText, filter === value && styles.filterTextOn]}>
                {label} ({count(value)})
              </Text>
            </Pressable>
          ))}
        </View>
      </View>

      {state === 'loading' && <ActivityIndicator style={styles.message} color={colors.accent} accessibilityLabel="Loading orders" />}

      {state === 'error' && (
        <View style={styles.message}>
          <Text style={styles.text}>The orders could not be loaded.</Text>
          <Button label="Try again" onPress={reload} />
        </View>
      )}

      {state === 'ready' && (
        <FlatList
          data={shown}
          keyExtractor={(order) => order.id}
          contentContainerStyle={styles.list}
          ListEmptyComponent={
            <View style={styles.message}>
              <Text style={styles.text}>{words ? `No orders match "${words}".` : 'No orders here.'}</Text>
              {words ? <Button kind="secondary" label="Clear search" onPress={() => setWords('')} /> : null}
            </View>
          }
          renderItem={({ item }) => (
            <Row order={item} open={open === item.id} onOpen={() => setOpen(open === item.id ? null : item.id)} onChange={change} />
          )}
        />
      )}

      {changed && (
        <View style={styles.notice} accessibilityLiveRegion="polite">
          <Text style={styles.noticeText}>
            {changed.order.customer} moved to {changed.to === 'packed' ? 'Packed' : 'To pack'}.
          </Text>
          <Pressable
            accessibilityRole="button"
            onPress={() => {
              setStatus(changed.order.id, changed.order.status);
              setChanged(null);
            }}
            style={styles.undo}
          >
            <Text style={styles.undoText}>Undo</Text>
          </Pressable>
        </View>
      )}
    </SafeAreaView>
  );
}

function Row({
  order,
  open,
  onOpen,
  onChange,
}: {
  order: Order;
  open: boolean;
  onOpen: () => void;
  onChange: (order: Order, to: Status) => void;
}) {
  const packed = order.status === 'packed';
  return (
    <View style={styles.row}>
      <Pressable accessibilityRole="button" accessibilityState={{ expanded: open }} onPress={onOpen} style={styles.summary}>
        <Text style={styles.customer}>{order.customer}</Text>
        <Text style={styles.label}>
          {order.id} · {order.area} · by {clock(order.deliverBy)}
        </Text>
        <Text style={styles.label}>
          {peso(order.total)} · {order.payment === 'cod' ? 'Cash on delivery' : 'Paid'} · {packed ? 'Packed' : 'To pack'}
        </Text>
      </Pressable>

      {open && (
        <View style={styles.detail}>
          {order.items.map((item) => (
            <View key={item.name} style={styles.item}>
              <Text style={[styles.text, styles.itemName]}>
                {item.quantity} × {item.name}
              </Text>
              <Text style={styles.text}>{peso(item.amount)}</Text>
            </View>
          ))}
          <Text style={styles.label}>{order.address}</Text>
          {order.note ? <Text style={styles.note}>{order.note}</Text> : null}
          <Button
            kind="secondary"
            label={`Call ${order.phone}`}
            hint={`Call ${order.customer}`}
            onPress={() => Linking.openURL(`tel:${order.phone.replace(/ /g, '')}`)}
          />
        </View>
      )}

      <Button
        kind={packed ? 'secondary' : 'primary'}
        label={packed ? 'Move back to To pack' : 'Mark packed'}
        hint={packed ? `Move ${order.customer} back to To pack` : `Mark ${order.customer} packed`}
        onPress={() => onChange(order, packed ? 'to-pack' : 'packed')}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  header: { padding: space.md, gap: space.sm },
  title: { ...type.title, color: colors.text },
  date: { ...type.label, color: colors.muted },
  search: {
    ...type.body,
    minHeight: 48,
    borderWidth: 1,
    borderColor: colors.control,
    borderRadius: radius.control,
    paddingHorizontal: space.md,
    color: colors.text,
  },
  filters: { flexDirection: 'row', gap: space.sm, flexWrap: 'wrap' },
  filter: {
    minHeight: 48,
    justifyContent: 'center',
    paddingHorizontal: space.md,
    borderRadius: radius.control,
    backgroundColor: colors.surface,
  },
  filterOn: { backgroundColor: colors.accent },
  filterText: { ...type.label, color: colors.text },
  filterTextOn: { color: colors.onAccent },
  list: { paddingHorizontal: space.md, paddingBottom: 96 },
  row: { paddingVertical: space.md, gap: space.sm, borderTopWidth: 1, borderTopColor: colors.line },
  summary: { minHeight: 48, gap: space.xs },
  customer: { ...type.strong, color: colors.text },
  label: { ...type.label, color: colors.muted },
  text: { ...type.body, color: colors.text },
  detail: { gap: space.sm, padding: space.md, borderRadius: radius.card, backgroundColor: colors.surface },
  item: { flexDirection: 'row', gap: space.md, justifyContent: 'space-between' },
  itemName: { flexShrink: 1 },
  note: { ...type.label, color: colors.warning },
  message: { padding: space.lg, gap: space.md, alignItems: 'center' },
  notice: {
    position: 'absolute',
    left: space.md,
    right: space.md,
    bottom: space.md,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.sm,
    paddingLeft: space.md,
    borderRadius: radius.card,
    backgroundColor: colors.text,
  },
  noticeText: { ...type.label, color: colors.background, flex: 1, paddingVertical: space.sm },
  undo: { minHeight: 48, paddingHorizontal: space.md, justifyContent: 'center' },
  undoText: { ...type.strong, color: '#A9D8B4' },
});
