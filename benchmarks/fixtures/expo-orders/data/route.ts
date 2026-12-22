import { useCallback, useState } from 'react';
import source from './route.json';

export type Stop = {
  id: string;
  customer: string;
  address: string;
  phone: string;
  toCollect: number;
  status: 'delivered' | 'waiting' | 'missed';
};

/** Sends the proof of delivery. Rejects when the phone has no signal. */
async function sendProof(id: string): Promise<void> {
  if (typeof navigator !== 'undefined' && navigator.onLine === false) {
    throw new Error(`No signal. ${id} was not sent.`);
  }
  await new Promise((done) => setTimeout(done, 300));
}

export function useRoute() {
  const [stops, setStops] = useState(source.stops as Stop[]);
  const [collected, setCollected] = useState(source.collected.total);

  const update = (id: string, status: Stop['status']) =>
    setStops((all) => all.map((stop) => (stop.id === id ? { ...stop, status } : stop)));

  const markDelivered = useCallback(async (stop: Stop) => {
    try {
      await sendProof(stop.id);
      update(stop.id, 'delivered');
      setCollected((sum) => sum + stop.toCollect);
    } catch {}
  }, []);

  const cancel = useCallback((stop: Stop) => update(stop.id, 'missed'), []);

  return { ...source, stops, collected, markDelivered, cancel };
}
