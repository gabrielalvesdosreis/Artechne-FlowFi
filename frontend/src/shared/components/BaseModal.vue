<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { X } from '@lucide/vue'

interface Props {
  open: boolean
  title: string
  maxWidthClass?: string
}

const props = withDefaults(defineProps<Props>(), {
  maxWidthClass: 'max-w-lg',
})

const emit = defineEmits<{
  close: []
}>()

function onKeyDown(event: KeyboardEvent) {
  if (event.key === 'Escape' && props.open) {
    emit('close')
  }
}

onMounted(() => window.addEventListener('keydown', onKeyDown))
onUnmounted(() => window.removeEventListener('keydown', onKeyDown))
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-50 flex items-center justify-center bg-[#12151C]/40 p-4"
      @click.self="emit('close')"
    >
      <div
        role="dialog"
        aria-modal="true"
        :aria-label="title"
        class="surface-card w-full rounded-2xl bg-white"
        :class="maxWidthClass"
      >
        <div class="flex items-center justify-between border-b border-[#DFE3EA] px-5 py-4">
          <h2 class="text-base font-bold text-[#12151C]">{{ title }}</h2>
          <button
            type="button"
            class="rounded-lg p-1.5 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
            aria-label="Fechar janela"
            @click="emit('close')"
          >
            <X class="h-4 w-4" :stroke-width="1.8" />
          </button>
        </div>

        <div class="p-5">
          <slot />
        </div>
      </div>
    </div>
  </Teleport>
</template>
