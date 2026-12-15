<script setup lang="ts">
import type { Component } from 'vue'

interface Props {
  icon?: Component
  title: string
  description: string
}

defineProps<Props>()
</script>

<template>
  <div
    class="flex flex-col items-start justify-center rounded-2xl border border-dashed border-[#CFD5E0] bg-white/70 px-6 py-8 text-left"
  >
    <div
      v-if="icon"
      class="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-[#ECEDF1] text-[#1C3294]"
    >
      <component :is="icon" class="h-5 w-5" :stroke-width="1.8" />
    </div>
    <h3 class="text-sm font-bold text-[#12151C]">{{ title }}</h3>
    <p class="mt-1 max-w-md text-sm text-[#596070]">{{ description }}</p>
    <div v-if="$slots.action" class="mt-4">
      <slot name="action" />
    </div>
  </div>
</template>
