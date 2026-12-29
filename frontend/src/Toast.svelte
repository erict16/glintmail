<script lang="ts">
  let { id, say, text, sub, error, hasLead }: {
    id?: string; say: string; text: string; sub?: string; error: boolean; hasLead: boolean;
  } = $props();
</script>
<div class={['toast', error && 'err', hasLead && 'has-lead']} data-id={id} data-say={say} role={error ? 'alert' : 'status'}>
  <span class="toast-text"><span class="toast-main">{text}</span>{#if sub}<span class="toast-sub" dir="auto">{sub}</span>{/if}</span>
</div>
