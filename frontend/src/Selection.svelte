<script lang="ts">
  let { count, title }: { count: number; title: string } = $props();
</script>
<div class="multi">
  <div class="multi-stack">
    {#each Array(Math.min(3, count)) as _, k}
      <span class="multi-card" style={`--k:${Math.min(3, count) - k - 1}`}></span>
    {/each}
  </div>
  <h2 data-n={count}>{title}</h2>
</div>
