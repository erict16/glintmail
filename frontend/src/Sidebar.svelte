<script lang="ts">
  function edges(nav: HTMLElement) {
    let frame = 0;
    function sync() {
      nav.classList.toggle("more-up", nav.scrollTop > 1);
      nav.classList.toggle("more-down", nav.scrollTop + nav.clientHeight < nav.scrollHeight - 1);
    }
    const resize = new ResizeObserver(sync);
    const children = new MutationObserver(() => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(sync);
    });
    resize.observe(nav);
    children.observe(nav, { childList: true });
    nav.addEventListener('scroll', sync, { passive: true });
    nav.addEventListener('transitionend', sync);
    return () => {
      resize.disconnect();
      children.disconnect();
      cancelAnimationFrame(frame);
      nav.removeEventListener('scroll', sync);
      nav.removeEventListener('transitionend', sync);
    };
  }
</script>
<aside class="side">
    <header class="side-top">
      <button class="acct-pill" id="win-account"></button>
      <div class="grow pywebview-drag-region"></div>
      <button class="icon-btn acct-btn" id="mac-account"></button>
      <button class="icon-btn" id="compose-btn" data-tip="compose"></button>
    </header>
    <nav {@attach edges} class="nav" id="nav"></nav>
    <div class="grow"></div>
    <div class="banner" id="banner" role="status" hidden></div>
    <button class="update-pill" id="update" hidden></button>
    <div class="side-foot" id="side-foot">
      <button class="nav-item" id="foot-settings"></button>
      <button class="nav-item" id="foot-shortcuts"></button>
    </div>
    <div class="side-grip" id="side-grip"></div>
  </aside>
