<script lang="ts">
  let { mod, t }: { mod: string; t: (key: string) => string } = $props();
  const groups: [string, [string, string][]][] = $derived([
    ['mailbox', [
      ['J  K', 'next_mail'], ['C', 'compose'], ['/', 'search'], [mod + 'R', 'sync_now'],
      [mod + 'Z', 'undo'], [mod + 'A', 'select_all'], [mod + 'Click', 'add_select'],
      ['⇧Click', 'range_select'], ['Esc', 'close_clear']
    ]],
    ['reading', [
      ['R', 'reply'], ['A', 'replyall'], ['F', 'forward'], ['E', 'archive_it'], ['#', 'trash_it'],
      ['V', 'move_to'], ['L', 'label_it'], ['U', 'unread'], ['S', 'flag'], [mod + 'P', 'print'],
      [mod + '+  ' + mod + '−', 'text_size'], [mod + '0', 'actual_size']
    ]],
    ['writing', [
      [mod + '↩', 'send'], [mod + 'S', 'save_draft'], [mod + 'B', 'bold'],
      [mod + 'I', 'italic'], [mod + 'U', 'underline'], [mod + 'K', 'link'], ['Esc', 'close']
    ]]
  ]);
</script>

<h2>{t('shortcuts')}</h2>
<div class="keys-grid">
  {#each groups as [title, rows]}
    <div class="keys-col">
      <h3>{t(title)}</h3>
      {#each rows as [keys, label]}
        <div class="keys-row"><span>{t(label)}</span><span class="keys">{#each keys.split(/\s{2}/) as key}<kbd>{key}</kbd>{/each}</span></div>
      {/each}
    </div>
  {/each}
</div>
