<script setup lang="ts">
import artechneLogoUrl from '@/assets/artechne-logo.png'

interface Props {
  variant?: 'duotone' | 'mono'
  sizeClass?: string
}

withDefaults(defineProps<Props>(), {
  variant: 'duotone',
  sizeClass: 'h-9 w-9',
})
</script>

<template>
  <img
    :src="artechneLogoUrl"
    alt="Marca Artechne"
    width="512"
    height="512"
    decoding="async"
    draggable="false"
    :class="['select-none object-contain shrink-0', sizeClass]"
  />
</template>
