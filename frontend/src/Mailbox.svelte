<script lang="ts">
  import { labels, tabs } from './sidebar';
  const active = $derived(!$tabs.hidden && $tabs.unread);
</script>
<section class="list-col" id="list-col">
    <header class="list-head">
      <div class="head-drag pywebview-drag-region"></div>
      <div class="head-drag low pywebview-drag-region"></div>
      <button class="here-btn" id="here-btn" aria-label={$labels.my_folders}></button>
      <div class={['list-tabs', $tabs.hidden && 'single']} id="list-tabs">
        <button type="button" class={['list-tab', !active && 'on']} id="head-title" dir="auto"
          aria-pressed={!active} onclick={() => $tabs.unread && $tabs.select(false)}>{$tabs.title}</button>
        <button type="button" class={['list-tab', active && 'on']} id="unread-btn" aria-pressed={active}
          hidden={$tabs.hidden} onclick={() => $tabs.select(!active)}>
          <span class="tab-label">{$tabs.label}</span>
          {#if $tabs.count > 0}<span class="tab-n">{$tabs.count}</span>{/if}
        </button>
      </div>
      <div class="grow pywebview-drag-region"></div>
      <label class="search" for="search">
        <span class="i" data-i="search"></span>
        <input id="search" type="text" spellcheck="false" autocomplete="off" readonly />
        <button class="icon-btn tiny" id="search-clear" aria-label={$labels.close_clear} hidden></button>
      </label>
      <button class="icon-btn" id="compose-btn" aria-label={$labels.compose}></button>
      <button class="icon-btn" id="search-btn" aria-label={$labels.search}></button>
      <button class="icon-btn" id="filter-btn" aria-label={$labels.filter}></button>
    </header>
    <!-- svelte-ignore a11y_no_noninteractive_tabindex (keyboard navigation of mail rows) -->
    <div class="rows" id="rows" tabindex="0"></div>
  </section>
