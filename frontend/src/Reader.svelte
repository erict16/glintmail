<script lang="ts">
  let toolbar: HTMLElement;
</script>
<main class="reader" id="reader">
    <header class="toolbar" id="toolbar" bind:this={toolbar}>
      <div class="tools" id="tools"></div>
      <div class="grow pywebview-drag-region"></div>
      <div class="tools" id="tools-end"></div>
    </header>
    <div class="pane" id="pane" onscroll={(e) => toolbar.classList.toggle('lined', e.currentTarget.scrollTop > 0)}></div>
  </main>
