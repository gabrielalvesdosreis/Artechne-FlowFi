<script setup lang="ts">
import { Calendar, ChevronLeft, ChevronRight, X } from '@lucide/vue'
import { computed, nextTick, onUnmounted, ref, watch } from 'vue'

interface Props {
  modelValue: string
  id?: string
  placeholder?: string
  clearable?: boolean
  disabled?: boolean
  ariaLabel?: string
  inputClass?: string
}

const props = withDefaults(defineProps<Props>(), {
  id: undefined,
  placeholder: 'Selecionar mês',
  clearable: false,
  disabled: false,
  ariaLabel: 'Selecionar mês de competência',
  inputClass: '',
})

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const MONTHS_SHORT = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
const MONTHS_FULL = [
  'Janeiro',
  'Fevereiro',
  'Março',
  'Abril',
  'Maio',
  'Junho',
  'Julho',
  'Agosto',
  'Setembro',
  'Outubro',
  'Novembro',
  'Dezembro',
]

function currentYm(): string {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`
}

function parseYm(raw: string | undefined): { y: number; m: number } | null {
  if (!raw) return null
  const match = /^(\d{4})-(\d{2})$/.exec(raw.trim())
  if (!match) return null
  const y = Number(match[1])
  const m = Number(match[2])
  if (m < 1 || m > 12) return null
  return { y, m }
}

const triggerEl = ref<HTMLElement | null>(null)
const popoverEl = ref<HTMLElement | null>(null)
const isOpen = ref(false)
const popoverStyle = ref<Record<string, string>>({})

const initial = parseYm(props.modelValue) ?? parseYm(currentYm())!
const viewYear = ref(initial.y)

const displayLabel = computed(() => {
  const parsed = parseYm(props.modelValue)
  if (!parsed) return props.placeholder
  return `${MONTHS_FULL[parsed.m - 1]} ${parsed.y}`
})

watch(
  () => props.modelValue,
  (val) => {
    const parsed = parseYm(val)
    if (parsed) viewYear.value = parsed.y
  },
)

function updatePosition() {
  if (!triggerEl.value || typeof window === 'undefined') return
  const rect = triggerEl.value.getBoundingClientRect()
  const popWidth = Math.min(264, window.innerWidth - 16)
  const estimatedHeight = 250
  const spaceBelow = window.innerHeight - rect.bottom - 12
  const openAbove = spaceBelow < estimatedHeight && rect.top > estimatedHeight

  const left = Math.max(8, Math.min(rect.left, window.innerWidth - popWidth - 8))
  const top = openAbove
    ? Math.max(8, rect.top - estimatedHeight - 6)
    : Math.min(window.innerHeight - estimatedHeight - 8, rect.bottom + 6)

  popoverStyle.value = {
    position: 'fixed',
    top: `${top}px`,
    left: `${left}px`,
    width: `${popWidth}px`,
  }
}

function toggleOpen() {
  if (props.disabled) return
  if (isOpen.value) {
    isOpen.value = false
    return
  }
  const parsed = parseYm(props.modelValue) ?? parseYm(currentYm())!
  viewYear.value = parsed.y
  isOpen.value = true
  void nextTick(updatePosition)
}

function selectMonth(monthNum: number) {
  const ym = `${String(viewYear.value).padStart(4, '0')}-${String(monthNum).padStart(2, '0')}`
  emit('update:modelValue', ym)
  isOpen.value = false
}

function selectCurrentMonth() {
  emit('update:modelValue', currentYm())
  isOpen.value = false
}

function clearMonth() {
  emit('update:modelValue', '')
  isOpen.value = false
}

function handleDocumentPointerDown(event: PointerEvent) {
  if (!isOpen.value) return
  const target = event.target as Node | null
  if (target && (triggerEl.value?.contains(target) || popoverEl.value?.contains(target))) {
    return
  }
  isOpen.value = false
}

function handleDocumentKeyDown(event: KeyboardEvent) {
  if (!isOpen.value) return
  if (event.key === 'Escape') {
    event.stopImmediatePropagation()
    isOpen.value = false
  }
}

function handleResizeOrScroll() {
  if (isOpen.value) updatePosition()
}

watch(isOpen, (open) => {
  if (typeof window === 'undefined') return
  if (open) {
    window.addEventListener('pointerdown', handleDocumentPointerDown, true)
    window.addEventListener('keydown', handleDocumentKeyDown, true)
    window.addEventListener('resize', handleResizeOrScroll)
    window.addEventListener('scroll', handleResizeOrScroll, true)
  } else {
    window.removeEventListener('pointerdown', handleDocumentPointerDown, true)
    window.removeEventListener('keydown', handleDocumentKeyDown, true)
    window.removeEventListener('resize', handleResizeOrScroll)
    window.removeEventListener('scroll', handleResizeOrScroll, true)
  }
})

onUnmounted(() => {
  if (typeof window === 'undefined') return
  window.removeEventListener('pointerdown', handleDocumentPointerDown, true)
  window.removeEventListener('keydown', handleDocumentKeyDown, true)
  window.removeEventListener('resize', handleResizeOrScroll)
  window.removeEventListener('scroll', handleResizeOrScroll, true)
})
</script>

<template>
  <div ref="triggerEl" class="relative inline-flex w-full items-center">
    <button
      :id="id"
      type="button"
      :disabled="disabled"
      :aria-label="ariaLabel"
      :class="[
        'flex w-full items-center justify-between gap-2 rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-left text-base text-[#12151C] transition-colors hover:border-[#C2C9D6] focus:border-[#1C3294] focus:outline-none disabled:bg-[#F4F5F7] disabled:text-[#7B8292] sm:text-sm',
        inputClass,
      ]"
      @click="toggleOpen"
    >
      <span class="font-mono-num truncate" :class="!modelValue ? 'text-[#7B8292]' : ''">
        {{ displayLabel }}
      </span>
      <span class="flex items-center gap-1 shrink-0">
        <span
          v-if="clearable && modelValue && !disabled"
          role="button"
          tabindex="0"
          aria-label="Limpar mês"
          class="rounded p-0.5 text-[#7B8292] hover:bg-[#ECEDF1] hover:text-[#12151C]"
          @click.stop="clearMonth"
          @keydown.enter.stop.prevent="clearMonth"
        >
          <X class="h-3.5 w-3.5" :stroke-width="2" />
        </span>
        <Calendar class="h-4 w-4 text-[#596070]" :stroke-width="1.8" />
      </span>
    </button>

    <Teleport to="body">
      <Transition name="popover-fade">
        <div
          v-if="isOpen"
          ref="popoverEl"
          data-modal-ignore
          class="modal-portal-popover z-[80] rounded-xl border border-[#DFE3EA] bg-white p-3 shadow-xl"
          :style="popoverStyle"
        >
          <div class="flex items-center justify-between border-b border-[#ECEDF1] pb-2">
            <button
              type="button"
              class="rounded-lg p-1.5 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
              aria-label="Ano anterior"
              @click="viewYear -= 1"
            >
              <ChevronLeft class="h-4 w-4" :stroke-width="2" />
            </button>
            <span class="font-mono-num text-xs font-bold text-[#12151C]">{{ viewYear }}</span>
            <button
              type="button"
              class="rounded-lg p-1.5 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
              aria-label="Próximo ano"
              @click="viewYear += 1"
            >
              <ChevronRight class="h-4 w-4" :stroke-width="2" />
            </button>
          </div>

          <div class="mt-2.5 grid grid-cols-3 gap-1.5">
            <button
              v-for="(label, idx) in MONTHS_SHORT"
              :key="label"
              type="button"
              class="rounded-lg px-2 py-2 text-xs font-semibold transition-colors"
              :class="
                modelValue === `${String(viewYear).padStart(4, '0')}-${String(idx + 1).padStart(2, '0')}`
                  ? 'bg-[#1C3294] text-white'
                  : currentYm() === `${String(viewYear).padStart(4, '0')}-${String(idx + 1).padStart(2, '0')}`
                    ? 'bg-[#1C3294]/10 text-[#1C3294] ring-1 ring-[#1C3294]/30 hover:bg-[#1C3294]/15'
                    : 'text-[#12151C] hover:bg-[#ECEDF1]'
              "
              @click="selectMonth(idx + 1)"
            >
              {{ label }}
            </button>
          </div>

          <div class="mt-2.5 flex items-center justify-between border-t border-[#ECEDF1] pt-2">
            <button
              type="button"
              class="rounded-md px-2 py-1 text-xs font-semibold text-[#1C3294] transition-colors hover:bg-[#1C3294]/10"
              @click="selectCurrentMonth"
            >
              Mês atual
            </button>
            <button
              type="button"
              class="rounded-md px-2 py-1 text-xs font-medium text-[#596070] transition-colors hover:bg-[#ECEDF1]"
              @click="isOpen = false"
            >
              Fechar
            </button>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>
