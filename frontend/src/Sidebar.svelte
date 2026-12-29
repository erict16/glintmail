<script lang="ts">
  const win = /Win/.test(navigator.platform || navigator.userAgent);
  let account = $state({ label: '', address: '', glyph: '', alert: false });
  function bindAccount(node: HTMLButtonElement) {
    const update = (e: Event) => { account = { ...account, ...(e as CustomEvent).detail }; };
    node.addEventListener('account', update);
    return () => node.removeEventListener('account', update);
  }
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
      {#if !win}<div class="grow pywebview-drag-region"></div>{/if}
      <button {@attach bindAccount} class={[win ? 'acct-pill' : 'icon-btn acct-btn', account.alert && 'alert']}
        id="account" data-tip={account.address} aria-label={account.address}>
        {#if win}
          <span class="acct-av">{(Array.from(account.label)[0] || '?').toUpperCase()}</span>
          <span class="acct-name">{account.label}</span>
        {/if}
        {@html account.glyph}
      </button>
      {#if win}<div class="grow pywebview-drag-region"></div>{/if}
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
