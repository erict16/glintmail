<script lang="ts"></script>
<section class="list-col" id="list-col">
    <header class="list-head">
      <div class="head-drag pywebview-drag-region"></div>
      <div class="head-drag low pywebview-drag-region"></div>
      <button class="here-btn" id="here-btn"></button>
      <div class="list-tabs" id="list-tabs">
        <button type="button" class="list-tab on" id="head-title" dir="auto"></button>
        <button type="button" class="list-tab" id="unread-btn" aria-pressed="false" hidden></button>
      </div>
      <div class="grow pywebview-drag-region"></div>
      <label class="search" for="search">
        <span class="i" data-i="search"></span>
        <input id="search" type="text" spellcheck="false" autocomplete="off" />
        <button class="icon-btn tiny" id="search-clear" hidden></button>
      </label>
      <button class="icon-btn" id="search-btn"></button>
      <button class="icon-btn" id="filter-btn"></button>
    </header>
    <!-- svelte-ignore a11y_no_noninteractive_tabindex (keyboard navigation of mail rows) -->
    <div class="rows" id="rows" tabindex="0"></div>
  </section>
