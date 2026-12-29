<script lang="ts">
  let { subject, placeholder, hint, font, size, gap }: {
    subject: string; placeholder: string; hint: string; font: string; size: number; gap: number;
  } = $props();
  // The native editing surface owns the selection and undo stack.
</script>
<div class="compose">
  <input class="subject-input" type="text" {placeholder} value={subject} spellcheck="true" />
  <div class="compose-atts" id="compose-atts"></div>
  <div class="editor" contenteditable="true" data-ph={hint} spellcheck="true"
    style={`font-family:${font};font-size:${size}px;--p-gap:${gap}px`}></div>
</div>
