<script setup lang="ts">
interface Props {
  variant?: 'duotone' | 'mono'
  sizeClass?: string
}

withDefaults(defineProps<Props>(), {
  variant: 'duotone',
  sizeClass: 'h-9 w-11',
})
</script>

<template>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="72 104 370 304"
    fill="none"
    :class="sizeClass"
    aria-label="Marca Artechne"
    role="img"
  >
    <path
      :fill="variant === 'duotone' ? '#1C3294' : 'currentColor'"
      fill-rule="evenodd"
      d="
        M 234 134
        L 285 220
        L 246 220
        L 234 195
        L 204 250
        L 219 250
        L 210 266
        L 195 266
        L 164 325
        L 120 325
        L 120 333
        L 159 333
        L 152 346
        L 113 346
        L 148 282
        L 120 282
        L 120 273
        L 153 273
        L 234 134 Z
        M 113 267.5 A 10 10 0 1 0 113.01 267.5 Z
        M 113 273 A 4.5 4.5 0 1 1 112.99 273 Z
        M 89 294.5
        L 116 294.5
        L 134 311
        L 163 311
        L 158 319
        L 131 319
        L 113 302.5
        L 89 302.5 Z
        M 89 288.5 A 10 10 0 1 0 89.01 288.5 Z
        M 89 294 A 4.5 4.5 0 1 1 88.99 294 Z
        M 113 319 A 10 10 0 1 0 113.01 319 Z
        M 113 324.5 A 4.5 4.5 0 1 1 112.99 324.5 Z
        M 270 271
        L 300 271
        L 300 304
        L 270 271 Z
        M 150 351
        C 188 391, 246 404, 294 395
        C 245 412, 184 397, 150 351 Z
      "
    />
    <path
      :fill="variant === 'duotone' ? '#371A86' : 'currentColor'"
      fill-rule="evenodd"
      d="
        M 232 225
        L 432 225
        Q 412 266 376 266
        L 344 266
        L 344 370
        Q 328 389 304 397
        L 304 266
        L 214 266
        Q 219 245 232 225 Z
        M 236 117
        C 316 105, 388 152, 408 221
        C 378 158, 312 117, 236 117 Z
        M 417 254
        C 418 296, 401 335, 372 360
        C 394 331, 408 295, 417 254 Z
      "
    />
  </svg>
</template>
