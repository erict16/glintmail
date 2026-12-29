<script lang="ts">
  let { label, escape }: { label: string; escape: string } = $props();
</script>
<div class="setup-drag pywebview-drag-region"></div>
<main class="wz-stage"></main>
<footer class="wz-foot away">
  <div class="wz-track" aria-hidden="true"><i class="wz-pip"></i><i class="wz-pip"></i><i class="wz-ring"></i></div>
  <div class="wz-count"></div>
  <div class="grow"></div>
  <button class="wz-btn quiet"><span>{label}</span><kbd>{escape}</kbd></button>
  <button class="wz-btn primary" aria-labelledby="wizard-action"></button>
</footer>
