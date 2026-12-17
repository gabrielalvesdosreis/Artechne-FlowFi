<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { X } from '@lucide/vue'

interface Props {
  open: boolean
  title: string
  subtitle?: string
  widthClass?: string
}

const props = withDefaults(defineProps<Props>(), {
  subtitle: '',
  widthClass: 'max-w-4xl',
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
      class="fixed inset-0 z-40 flex justify-end bg-[#12151C]/35 backdrop-blur-[1px]"
      @click.self="emit('close')"
    >
      <section
        role="dialog"
        aria-modal="true"
        :aria-label="title"
        class="flex h-full w-full flex-col border-l border-[#DFE3EA] bg-[#F4F5F7] shadow-2xl"
        :class="widthClass"
      >
        <header
          class="flex shrink-0 items-center justify-between border-b border-[#DFE3EA] bg-white px-6 py-4"
        >
          <div>
            <h2 class="text-base font-bold text-[#12151C]">{{ title }}</h2>
            <p v-if="subtitle" class="mt-0.5 text-xs text-[#596070]">{{ subtitle }}</p>
          </div>
          <button
            type="button"
            class="rounded-lg border border-[#DFE3EA] bg-white p-1.5 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
            aria-label="Fechar painel"
            @click="emit('close')"
          >
            <X class="h-4 w-4" :stroke-width="1.8" />
          </button>
        </header>

        <div class="flex-1 overflow-y-auto p-6">
          <slot />
        </div>
      </section>
    </div>
  </Teleport>
</template>
