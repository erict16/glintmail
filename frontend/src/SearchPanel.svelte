<script lang="ts">
  let { label, clear, inList, key, icon }: {
    label: string; clear: string; inList: string; key: string; icon: (id: string, cls?: string) => string;
  } = $props();
</script>
<div class="sp-scrim blank">
  <div class="sp" role="dialog" aria-modal="true" aria-label={label}>
    <label class="sp-box">{@html icon('search')}<input type="text" spellcheck="false" autocomplete="off" dir="auto" placeholder={label}
      aria-label={label} role="combobox" aria-expanded="true" aria-autocomplete="list" aria-controls="sp-list" />
      <button class="icon-btn tiny sp-clear" aria-label={clear} hidden>{@html icon('x')}</button></label>
    <div class="scopes" role="tablist" aria-label={label}></div>
    <div class="sp-list" id="sp-list" role="listbox" aria-label={label}></div>
    <div class="sp-foot"><span class="sp-note"></span><button class="sp-all"><span>{inList}</span><kbd>{key}</kbd></button></div>
  </div>
</div>
