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
  widthClass: 'max-w-full sm:max-w-[92vw] lg:max-w-[82vw] 2xl:max-w-[1440px]',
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
    <Transition name="drawer-slide">
      <div
        v-if="open"
        class="fixed inset-0 z-40 flex justify-end bg-[#12151C]/35"
        @click.self="emit('close')"
      >
        <section
          role="dialog"
          aria-modal="true"
          :aria-label="title"
          class="drawer-panel flex h-full w-full flex-col border-l border-[#DFE3EA] bg-[#F4F5F7] shadow-2xl"
          :class="widthClass"
        >
          <header
            class="flex shrink-0 items-center justify-between gap-3 border-b border-[#DFE3EA] bg-white px-4 py-3.5 sm:px-6 sm:py-4"
          >
            <div class="min-w-0 flex-1">
              <h2 class="break-words text-base font-bold text-[#12151C]">{{ title }}</h2>
              <p v-if="subtitle" class="mt-0.5 break-words text-xs text-[#596070]">{{ subtitle }}</p>
            </div>
            <button
              type="button"
              class="shrink-0 rounded-lg border border-[#DFE3EA] bg-white p-1.5 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
              aria-label="Fechar painel"
              @click="emit('close')"
            >
              <X class="h-4 w-4" :stroke-width="1.8" />
            </button>
          </header>

          <div class="flex-1 overflow-y-auto overscroll-contain p-4 sm:p-6">
            <slot />
          </div>
        </section>
      </div>
    </Transition>
  </Teleport>
</template>
