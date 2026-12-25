<script lang="ts"></script>
<div class="we-art" aria-hidden="true">
  <svg viewBox="0 0 440 240" fill="none" aria-hidden="true">
    <defs>
      <linearGradient id="we-g1" x1="0%" y1="30%" x2="100%" y2="65%">
        <stop offset="0%" stop-color="var(--we-p1a)"/>
        <stop offset="100%" stop-color="var(--we-p1b)"/>
      </linearGradient>
      <linearGradient id="we-g2" x1="10%" y1="5%" x2="90%" y2="95%">
        <stop offset="0%" stop-color="var(--we-p2a)"/>
        <stop offset="100%" stop-color="var(--we-p2b)"/>
      </linearGradient>
    </defs>

    <!-- Curly loop-de-loop ("pig-tail") round-dot flight trail, uniform monochrome tone -->
    <path
      class="we-trail"
      d="M 56 174 C 98 178, 142 148, 152 118 C 158 98, 140 84, 126 94 C 112 104, 114 130, 136 138 C 162 147, 194 132, 218 115"
      stroke="currentColor"
      stroke-width="2.3"
      stroke-linecap="round"
      stroke-dasharray="2 8.5"
    />

    <!-- Optically balanced flat monochrome macOS-icon paper plane (nudged slightly up-right) -->
    <g class="we-plane" transform="translate(198 58) scale(0.35) rotate(4 125 125)">
      <!-- Underside keel tuck -->
      <path d="M 108 158 L 142 176 L 95 189 Z" fill="var(--we-p4)"/>
      <!-- Inner shadow fold (valley crease) -->
      <path d="M 84 143 L 220 52 L 109 159 L 96 187 C 93 193, 86 191, 85 184 Z" fill="var(--we-p3)"/>
      <!-- Upper-left wing (trimmed sleeker to balance the right wing) -->
      <path d="M 44 114 C 36 117, 37 128, 46 131 L 84 143 L 221 52 C 227 48, 222 41, 215 44 Z" fill="url(#we-g1)"/>
      <!-- Lower-right wing (glider sweep, unified nose) -->
      <path d="M 108 158 L 166 192 C 174 197, 183 192, 186 183 L 225 53 C 227 46, 220 43, 215 48 Z" fill="url(#we-g2)"/>
    </g>
  </svg>
</div>
