<script lang="ts">
  import Sidebar from './Sidebar.svelte';
  import Mailbox from './Mailbox.svelte';
  import Reader from './Reader.svelte';
</script>

<div id="app" class="app" hidden>
  <Sidebar />
  <div class="side-scrim" id="side-scrim"></div>

  <Mailbox />

  <div class="splitter" id="splitter"></div>

  <Reader />
</div>

<div id="setup" class="setup" hidden></div>
<div id="layer"></div>
<div class="win-ctl" id="win-ctl" hidden></div>
<div id="toasts" class="toasts"></div>
