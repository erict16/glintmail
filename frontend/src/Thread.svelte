<script lang="ts">
  // subject is escaped before the search highlighter adds its <mark> tags.
  let { multi, subject }: { multi: boolean; subject: string } = $props();
</script>
<div class={['doc', multi && 'thread']}><h1 class="doc-subject" dir="auto">{@html subject}</h1></div>
