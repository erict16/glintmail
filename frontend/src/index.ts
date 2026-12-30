export { account, tabs, labels as controlLabels } from './sidebar';
import { mount, unmount, flushSync } from 'svelte';
import Welcome from './Welcome.svelte';
import Shortcuts from './Shortcuts.svelte';

export function shortcuts(mod: string, t: (key: string) => string) {
  const node = document.createElement('div');
  const instance = mount(Shortcuts, { target: node, props: { mod, t } });
  flushSync();
  return { node, dispose: () => unmount(instance) };
}

export function mountWelcome(node: HTMLElement) {
  const instance = mount(Welcome, { target: node });
  flushSync();
  return {
    dispose: () => unmount(instance),
  };
}

import type { Component } from 'svelte';
import Desktop from './Desktop.svelte';
import Compose from './Compose.svelte';
import Thread from './Thread.svelte';
import Settings from './Settings.svelte';
import Selection from './Selection.svelte';
import TimePicker from './TimePicker.svelte';
import Reminders from './Reminders.svelte';
import Sheet from './Sheet.svelte';
import Menu from './Menu.svelte';
import Toast from './Toast.svelte';
import Setup from './Setup.svelte';
import Scopes from './Scopes.svelte';
import SearchPanel from './SearchPanel.svelte';

mount(Desktop, { target: document.body });
flushSync();

// Controllers move the root element to preserve focus, keyed rows and outgoing
// CSS animations. Dispose after the host actually removes it, never on a timer.
function view<P extends Record<string, unknown>>(component: Component<P>, host: string) {
  return (props: P) => {
    const target = document.createElement('div');
    const instance = mount(component, { target, props });
    flushSync();
    const node = target.firstElementChild as HTMLElement;
    let attached = false;
    const observer = new MutationObserver(() => {
      if (node.isConnected) { attached = true; return; }
      if (!attached) return;
      observer.disconnect();
      void unmount(instance);
    });
    observer.observe(document.getElementById(host)!, { childList: true });
    return node;
  };
}
export const composeView = view(Compose, 'pane');
export const threadView = view(Thread, 'pane');
export const selectionView = view(Selection, 'pane');
export const settingsView = view(Settings, 'layer');
export const timePicker = view(TimePicker, 'layer');
export const remindersView = view(Reminders, 'layer');
export const sheetView = view(Sheet, 'layer');
export const menuView = view(Menu, 'layer');
export const searchPanel = view(SearchPanel, 'layer');
export const toastView = view(Toast, 'toasts');

export function setupView(target: HTMLElement, logo: string, translate: (key: string) => string, icon: (name: string, size: string) => string) {
  const instance = mount(Setup, { target, props: { logo, icon, translate } });
  flushSync();
  return { refresh: () => flushSync(() => instance.refresh()), dispose: () => unmount(instance) };
}

export function scopeView(target: HTMLElement, keys: string[], mod: string, select: (key: string) => void) {
  const instance = mount(Scopes, { target, props: { keys, mod, select } });
  return (key: string, labels: string[]) => flushSync(() => instance.update(key, labels));
}
