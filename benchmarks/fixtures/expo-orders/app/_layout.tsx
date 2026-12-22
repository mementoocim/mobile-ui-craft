import Ionicons from '@expo/vector-icons/Ionicons';
import { Tabs } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { OrdersProvider } from '../data/orders';
import { colors } from '../theme';

export default function Layout() {
  return (
    <OrdersProvider>
      <StatusBar style="dark" />
      <Tabs
        screenOptions={{
          headerShown: false,
          tabBarActiveTintColor: colors.accent,
          tabBarInactiveTintColor: colors.muted,
          tabBarLabelStyle: { fontSize: 12, lineHeight: 16 },
          tabBarStyle: { backgroundColor: colors.background, borderTopColor: colors.line },
        }}
      >
        <Tabs.Screen
          name="index"
          options={{
            title: 'Orders',
            tabBarIcon: ({ color, size }) => <Ionicons name="receipt-outline" color={color as string} size={size} />,
          }}
        />
        <Tabs.Screen
          name="delivery"
          options={{
            title: 'Delivery',
            tabBarIcon: ({ color, size }) => <Ionicons name="bicycle-outline" color={color as string} size={size} />,
          }}
        />
      </Tabs>
    </OrdersProvider>
  );
}
