<script lang="ts">
  let { keys, mod, select }: { keys: string[]; mod: string; select: (key: string) => void } = $props();
  let active = $state('');
  let labels = $state.raw<string[]>([]);
  export function update(key: string, names: string[]) {
    active = key;
    labels = names;
  }
</script>
{#each keys as key, i}
  <button class={['scope', key === active && 'on']} role="tab" data-scope={key}
    aria-selected={key === active} tabindex={key === active ? 0 : -1}
    title={mod + (i + 1)} onclick={() => select(key)}>{labels[i]}</button>
{/each}
