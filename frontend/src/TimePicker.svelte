<script lang="ts">
  let { t, icon, title, zone, initial, epoch, close, choose }: {
    t: (key: string) => string; icon: (name: string, size?: string) => string;
    title: string; zone: string; initial: string; epoch: (y: number, m: number, d: number, h: number, min: number) => number;
    close: () => void; choose: (ts: number) => void;
  } = $props();
  let date = $state(''), time = $state('08:00'), invalid = $state(false);
  $effect(() => { date = initial; });
  function submit(e: SubmitEvent) {
    e.preventDefault();
    const [y,m,d] = date.split('-').map(Number), [h,min] = time.split(':').map(Number);
    const at = epoch(y,m,d,h,min);
    if (!at || at * 1000 < Date.now() + 30000) { invalid = true; return; }
    close();
    choose(at);
  }
</script>
<form class="pick-time" onsubmit={submit}>
  <h2>{@html icon('calendar-clock')}{t(title)}</h2>
  <div class="form">
    <div class="two-even">
      <label><span class="lab">{t('date')}</span><input type="date" required bind:value={date} /></label>
      <label><span class="lab">{t('time')}</span><input type="time" required step="60" bind:value={time} /></label>
    </div>
    <div class="note">{@html icon('globe','small')}{zone}</div>
    {#if invalid}<div class="msg-err" role="alert">{@html icon('triangle-alert')}{t('pick_future')}</div>{/if}
  </div>
  <div class="sheet-acts">
    <button type="button" class="btn" onclick={close}>{t('cancel')}</button>
    <button type="submit" class="btn primary">{t('schedule')}</button>
  </div>
</form>
