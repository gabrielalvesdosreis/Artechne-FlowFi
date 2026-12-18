<script setup lang="ts">
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { X } from '@lucide/vue'

interface Props {
  open: boolean
  title: string
  maxWidthClass?: string
  persistent?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  maxWidthClass: 'max-w-lg',
  persistent: true,
})

const emit = defineEmits<{
  close: []
}>()

const dialogEl = ref<HTMLElement | null>(null)
const nudging = ref(false)
let pointerDownOnBackdrop = false
const activeTimers: number[] = []

function clearAllTimers() {
  while (activeTimers.length > 0) {
    const id = activeTimers.pop()
    if (id !== undefined) window.clearTimeout(id)
  }
}

function resolveCancelTargets(): HTMLButtonElement[] {
  if (!dialogEl.value) return []
  const buttons = Array.from(dialogEl.value.querySelectorAll('button'))
  const cancelButtons = buttons.filter((btn) => {
    if (btn.dataset.modalCancel !== undefined) return true
    return btn.getAttribute('type') === 'button' && btn.textContent?.trim().toLowerCase() === 'cancelar'
  })
  return cancelButtons.length > 0
    ? cancelButtons
    : buttons.filter((btn) => btn.getAttribute('aria-label') === 'Fechar janela')
}

function setCancelHighlight(active: boolean) {
  for (const btn of resolveCancelTargets()) {
    btn.classList.toggle('modal-cancel-blink', active)
  }
}

function triggerCloseHint() {
  clearAllTimers()
  nudging.value = false
  setCancelHighlight(false)

  window.requestAnimationFrame(async () => {
    nudging.value = true
    await nextTick()
    setCancelHighlight(true)

    // Pisca em vermelho duas vezes mesmo quando prefers-reduced-motion está ativo no sistema.
    activeTimers.push(window.setTimeout(() => setCancelHighlight(false), 220))
    activeTimers.push(window.setTimeout(() => setCancelHighlight(true), 350))
    activeTimers.push(
      window.setTimeout(() => {
        nudging.value = false
        setCancelHighlight(false)
      }, 650),
    )
  })
}

function onBackdropMouseDown(event: MouseEvent) {
  pointerDownOnBackdrop = event.target === event.currentTarget
}

function onBackdropClick(event: MouseEvent) {
  if (event.target !== event.currentTarget || !pointerDownOnBackdrop) {
    pointerDownOnBackdrop = false
    return
  }
  pointerDownOnBackdrop = false
  if (props.persistent) {
    triggerCloseHint()
  } else {
    emit('close')
  }
}

function onKeyDown(event: KeyboardEvent) {
  if (event.key === 'Escape' && props.open) {
    if (props.persistent) {
      triggerCloseHint()
    } else {
      emit('close')
    }
  }
}

watch(
  () => props.open,
  (isOpen) => {
    if (!isOpen) {
      clearAllTimers()
      nudging.value = false
      pointerDownOnBackdrop = false
      setCancelHighlight(false)
    }
  },
)

onMounted(() => window.addEventListener('keydown', onKeyDown))
onUnmounted(() => {
  clearAllTimers()
  window.removeEventListener('keydown', onKeyDown)
})
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-50 flex items-center justify-center bg-[#12151C]/40 p-4"
      @mousedown="onBackdropMouseDown"
      @click="onBackdropClick"
    >
      <div
        ref="dialogEl"
        role="dialog"
        aria-modal="true"
        :aria-label="title"
        class="surface-card w-full rounded-2xl bg-white"
        :class="[maxWidthClass, { 'modal-nudge': nudging }]"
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
