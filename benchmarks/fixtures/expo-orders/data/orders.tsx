import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from 'react';
import source from './orders.json';

export type Status = 'to-pack' | 'packed';
export type Order = {
  id: string;
  customer: string;
  area: string;
  address: string;
  phone: string;
  deliverBy: string;
  payment: 'cod' | 'paid';
  status: Status;
  items: { name: string; quantity: number; price: number; amount: number }[];
  total: number;
  note?: string;
};

type Orders = {
  state: 'loading' | 'error' | 'ready';
  orders: Order[];
  reload: () => void;
  setStatus: (id: string, status: Status) => void;
};

const Context = createContext<Orders | null>(null);

async function fetchOrders(): Promise<Order[]> {
  await new Promise((done) => setTimeout(done, 250));
  return source.orders as Order[];
}

export function OrdersProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<Orders['state']>('loading');
  const [orders, setOrders] = useState<Order[]>([]);

  const reload = useCallback(() => {
    setState('loading');
    fetchOrders().then(
      (found) => {
        setOrders(found);
        setState('ready');
      },
      () => setState('error'),
    );
  }, []);

  useEffect(reload, [reload]);

  const setStatus = useCallback((id: string, status: Status) => {
    setOrders((all) => all.map((order) => (order.id === id ? { ...order, status } : order)));
  }, []);

  return <Context.Provider value={{ state, orders, reload, setStatus }}>{children}</Context.Provider>;
}

export function useOrders() {
  const value = useContext(Context);
  if (!value) throw new Error('useOrders needs OrdersProvider');
  return value;
}
