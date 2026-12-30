<script lang="ts">
  let { logo, icon, translate }: { translate: (key: string) => string; logo: string; icon: (name: string, size: string) => string } = $props();
  let t = $state((key: string) => translate(key));
  export function refresh() { t = (key: string) => translate(key); }
</script>
<div class="setup-drag pywebview-drag-region"></div>
<main class="setup-scroll">
  <form class="setup-card form" novalidate>
    <header>
      <img class="logo" src={logo} alt="Glintmail" />
      <h1>{t("setup_title")}</h1>
    </header>
    <div class="setup-warning" hidden>
      <span></span> <button type="button">{t("cfg_show")}</button>
    </div>
    <div class="stack">
      <label class="lab" for="setup-email">{t("email")}</label>
      <input id="setup-email" name="user" type="email" placeholder="name@company.com" spellcheck="false" autocomplete="username" required />
    </div>
    <div class="stack">
      <label class="lab" for="setup-password">{t("password")}</label>
      <div class="setup-secret">
        <input id="setup-password" name="password" type="password" autocomplete="current-password" required />
        <button type="button" aria-controls="setup-password">{t("show")}</button>
      </div>
      <div class="setup-hint" hidden></div>
    </div>
    <div>
      <button class="disclose" type="button" aria-expanded="false" aria-controls="setup-servers">
        {@html icon("chevron-right", "small")}<span>{t("servers")}</span>
      </button>
      <div id="setup-servers" hidden>
        {#each ["imap", "smtp"] as key}
          <div class="stack">
            <label class="lab" for={'setup-' + key}>{t(key === 'imap' ? 'incoming' : 'outgoing')}</label>
            <div class="two">
              <input type="text" id={'setup-' + key} name={key + '_host'} autocomplete="off" spellcheck="false" />
              <input type="number" name={key + '_port'} min="1" max="65535" value={key === 'imap' ? 993 : 465} aria-label={key.toUpperCase() + " " + t("setup_port")} />
            </div>
          </div>
        {/each}
      </div>
    </div>
    <div class="msg-err" role="alert" hidden></div>
    <button class="btn primary" type="submit" aria-live="polite">{t("sign_in")}</button>
  </form>
</main>
