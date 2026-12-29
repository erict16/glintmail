<script lang="ts">
  type Reminder = {id: string; mode: string; subject: string; wake_at: number};
  let { rows, t, time, open, cancel, close }: {
    rows: Reminder[]; t: (key: string) => string; time: (ts: number) => string;
    open: (id: string) => void; cancel: (id: string) => Promise<boolean>; close: () => void;
  } = $props();
  let removed = $state<string[]>([]);
  let items = $derived(rows.filter(r => !removed.includes(r.id)));
</script>
<div class="reminders">
  <h2>{t('reminders')}</h2>
  {#each items as row (row.id)}
    <div class="reminder-row">
      <button class="reminder-link" onclick={() => open(row.id)}>
        <span dir="auto">{row.subject || t('no_subject')}</span>
        <small>{t(row.mode)} · {time(row.wake_at)}</small>
      </button>
      <button class="btn" onclick={async () => { if (await cancel(row.id)) removed.push(row.id); }}>{t('remove')}</button>
    </div>
  {:else}
    <p class="note">{t('no_reminders')}</p>
  {/each}
  <div class="sheet-acts"><button class="btn" onclick={close}>{t('close')}</button></div>
</div>
