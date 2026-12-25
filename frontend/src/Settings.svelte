<script lang="ts">
  let { save, cancel }: { save: string; cancel: string } = $props();
</script>
<div class="settings-wrap">
  <div class="settings">
    <div class="settings-nav"></div>
    <div class="settings-body"></div>
  </div>
  <div class="settings-foot">
    <span class="grow"></span>
    <button class="btn quiet">{cancel}</button>
    <button class="btn primary">{save}</button>
  </div>
</div>
