<script lang="ts">
  let { wide }: { wide: boolean } = $props();
</script>
<div class="scrim"><div class={['sheet', wide && 'wide']} role="dialog"></div></div>
