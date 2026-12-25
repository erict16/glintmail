<script lang="ts">
  type Item = '-' | {note: string} | {
    icon: string; color?: string; label: string; key?: string; on?: boolean; hint?: string; run: () => void;
  };
  let { items, above, close, icon }: {
    items: Item[]; above: boolean; close: () => void; icon: (id: string, cls?: string) => string;
  } = $props();
</script>
<div class={['menu', above && 'above']} role="menu">
  {#each items as item}
    {#if item === '-'}
      <hr />
    {:else if 'note' in item}
      <div class="menu-note">{item.note}</div>
    {:else}
      <button role="menuitem" data-c={item.color || undefined} data-k={item.key?.length === 1 ? item.key : undefined}
        onclick={() => { close(); item.run(); }}>{@html icon(item.icon)}<span class="label">{item.label}</span>{#if item.on}{@html icon('check', 'small on-mark')}{:else if item.key}<span class="grow"></span><kbd>{item.key}</kbd>{:else if item.hint}<span class="grow"></span><span class="hint">{item.hint}</span>{/if}</button>
    {/if}
  {/each}
</div>
