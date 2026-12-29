import { writable } from 'svelte/store';

export const account = writable({ label: '', address: '', glyph: '', alert: false });
export const tabs = writable({
  title: '', label: '', count: 0, hidden: true, unread: false,
  select: (_unread: boolean) => {},
});

export const labels = writable<Record<string, string>>({});
