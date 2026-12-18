<script setup lang="ts">
import { Calendar, ChevronLeft, ChevronRight, X } from '@lucide/vue'
import { computed, nextTick, onUnmounted, ref, watch } from 'vue'

interface Props {
  modelValue: string | null | undefined
  id?: string
  placeholder?: string
  required?: boolean
  clearable?: boolean
  disabled?: boolean
  ariaLabel?: string
  inputClass?: string
}

const props = withDefaults(defineProps<Props>(), {
  id: undefined,
  placeholder: 'dd/mm/aaaa',
  required: false,
  clearable: false,
  disabled: false,
  ariaLabel: 'Selecionar data',
  inputClass: '',
})

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const MONTH_NAMES = [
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

const WEEKDAYS = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb']

function todayIso(): string {
  const now = new Date()
  const y = now.getFullYear()
  const m = String(now.getMonth() + 1).padStart(2, '0')
  const d = String(now.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

function parseIso(iso: string | null | undefined): { y: number; m: number; d: number } | null {
  if (!iso) return null
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso.trim())
  if (!match) return null
  const y = Number(match[1])
  const m = Number(match[2])
  const d = Number(match[3])
  const candidate = new Date(y, m - 1, d)
  if (candidate.getFullYear() !== y || candidate.getMonth() !== m - 1 || candidate.getDate() !== d) {
    return null
  }
  return { y, m, d }
}

function toIso(y: number, m: number, d: number): string {
  return `${String(y).padStart(4, '0')}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
}

function isoToDisplay(iso: string | null | undefined): string {
  const parsed = parseIso(iso)
  if (!parsed) return ''
  return `${String(parsed.d).padStart(2, '0')}/${String(parsed.m).padStart(2, '0')}/${String(parsed.y).padStart(4, '0')}`
}

const triggerWrapEl = ref<HTMLElement | null>(null)
const popoverEl = ref<HTMLElement | null>(null)
const isOpen = ref(false)
const displayText = ref(isoToDisplay(props.modelValue))

const initialParsed = parseIso(props.modelValue) ?? parseIso(todayIso())!
const viewYear = ref(initialParsed.y)
const viewMonth = ref(initialParsed.m)
const pickingMonths = ref(false)

const popoverStyle = ref<Record<string, string>>({})

watch(
  () => props.modelValue,
  (val) => {
    displayText.value = isoToDisplay(val)
    const parsed = parseIso(val)
    if (parsed) {
      viewYear.value = parsed.y
      viewMonth.value = parsed.m
    }
  },
)

interface CalendarCell {
  iso: string
  day: number
  inMonth: boolean
  isToday: boolean
  isSelected: boolean
}

const calendarCells = computed<CalendarCell[]>(() => {
  const firstDay = new Date(viewYear.value, viewMonth.value - 1, 1)
  const startOffset = firstDay.getDay()
  const gridStart = new Date(viewYear.value, viewMonth.value - 1, 1 - startOffset)
  const today = todayIso()
  const selected = props.modelValue ?? ''

  const cells: CalendarCell[] = []
  for (let i = 0; i < 42; i++) {
    const dt = new Date(gridStart.getFullYear(), gridStart.getMonth(), gridStart.getDate() + i)
    const iso = toIso(dt.getFullYear(), dt.getMonth() + 1, dt.getDate())
    cells.push({
      iso,
      day: dt.getDate(),
      inMonth: dt.getMonth() === viewMonth.value - 1,
      isToday: iso === today,
      isSelected: iso === selected,
    })
  }
  return cells
})

function updatePosition() {
  if (!triggerWrapEl.value || typeof window === 'undefined') return
  const rect = triggerWrapEl.value.getBoundingClientRect()
  const popWidth = Math.min(296, window.innerWidth - 16)
  const estimatedHeight = 336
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

function openCalendar() {
  if (props.disabled) return
  const parsed = parseIso(props.modelValue) ?? parseIso(todayIso())!
  viewYear.value = parsed.y
  viewMonth.value = parsed.m
  pickingMonths.value = false
  isOpen.value = true
  void nextTick(updatePosition)
}

function closeCalendar() {
  isOpen.value = false
  pickingMonths.value = false
}

function toggleCalendar() {
  if (isOpen.value) {
    closeCalendar()
  } else {
    openCalendar()
  }
}

function stepMonth(delta: number) {
  const dt = new Date(viewYear.value, viewMonth.value - 1 + delta, 1)
  viewYear.value = dt.getFullYear()
  viewMonth.value = dt.getMonth() + 1
}

function selectDay(iso: string) {
  emit('update:modelValue', iso)
  displayText.value = isoToDisplay(iso)
  closeCalendar()
}

function selectToday() {
  const today = todayIso()
  selectDay(today)
}

function clearDate() {
  emit('update:modelValue', '')
  displayText.value = ''
  closeCalendar()
}

function selectMonthTile(monthNum: number) {
  viewMonth.value = monthNum
  pickingMonths.value = false
}

function onTextInput(event: Event) {
  const input = event.target as HTMLInputElement
  const digits = input.value.replace(/\D/g, '').slice(0, 8)
  let formatted = digits
  if (digits.length > 4) {
    formatted = `${digits.slice(0, 2)}/${digits.slice(2, 4)}/${digits.slice(4)}`
  } else if (digits.length > 2) {
    formatted = `${digits.slice(0, 2)}/${digits.slice(2)}`
  }
  displayText.value = formatted

  if (digits.length === 0 && props.clearable) {
    emit('update:modelValue', '')
    return
  }

  if (digits.length === 8) {
    const day = Number(digits.slice(0, 2))
    const month = Number(digits.slice(2, 4))
    const year = Number(digits.slice(4, 8))
    const iso = toIso(year, month, day)
    if (parseIso(iso)) {
      emit('update:modelValue', iso)
      viewYear.value = year
      viewMonth.value = month
    }
  }
}

function onTextBlur() {
  if (!displayText.value.trim()) {
    if (props.clearable) {
      emit('update:modelValue', '')
    } else {
      displayText.value = isoToDisplay(props.modelValue)
    }
    return
  }
  const digits = displayText.value.replace(/\D/g, '')
  if (digits.length === 8) {
    const iso = toIso(Number(digits.slice(4, 8)), Number(digits.slice(2, 4)), Number(digits.slice(0, 2)))
    if (parseIso(iso)) {
      emit('update:modelValue', iso)
      displayText.value = isoToDisplay(iso)
      return
    }
  }
  displayText.value = isoToDisplay(props.modelValue)
}

function handleDocumentPointerDown(event: PointerEvent) {
  if (!isOpen.value) return
  const target = event.target as Node | null
  if (
    target &&
    (triggerWrapEl.value?.contains(target) || popoverEl.value?.contains(target))
  ) {
    return
  }
  closeCalendar()
}

function handleDocumentKeyDown(event: KeyboardEvent) {
  if (!isOpen.value) return
  if (event.key === 'Escape') {
    event.stopImmediatePropagation()
    closeCalendar()
  }
}

function handleWindowResizeOrScroll() {
  if (isOpen.value) {
    updatePosition()
  }
}

watch(isOpen, (open) => {
  if (typeof window === 'undefined') return
  if (open) {
    window.addEventListener('pointerdown', handleDocumentPointerDown, true)
    window.addEventListener('keydown', handleDocumentKeyDown, true)
    window.addEventListener('resize', handleWindowResizeOrScroll)
    window.addEventListener('scroll', handleWindowResizeOrScroll, true)
  } else {
    window.removeEventListener('pointerdown', handleDocumentPointerDown, true)
    window.removeEventListener('keydown', handleDocumentKeyDown, true)
    window.removeEventListener('resize', handleWindowResizeOrScroll)
    window.removeEventListener('scroll', handleWindowResizeOrScroll, true)
  }
})

onUnmounted(() => {
  if (typeof window === 'undefined') return
  window.removeEventListener('pointerdown', handleDocumentPointerDown, true)
  window.removeEventListener('keydown', handleDocumentKeyDown, true)
  window.removeEventListener('resize', handleWindowResizeOrScroll)
  window.removeEventListener('scroll', handleWindowResizeOrScroll, true)
})
</script>

<template>
  <div ref="triggerWrapEl" class="relative flex items-center">
    <input
      :id="id"
      :value="displayText"
      type="text"
      inputmode="numeric"
      maxlength="10"
      :placeholder="placeholder"
      :required="required"
      :disabled="disabled"
      :aria-label="ariaLabel"
      :class="[
        'font-mono-num w-full rounded-lg border border-[#DFE3EA] bg-white py-2 pl-3 text-base text-[#12151C] placeholder-[#7B8292] transition-colors focus:border-[#1C3294] focus:outline-none disabled:bg-[#F4F5F7] disabled:text-[#7B8292] sm:text-sm',
        clearable && modelValue ? 'pr-16' : 'pr-10',
        inputClass,
      ]"
      @input="onTextInput"
      @blur="onTextBlur"
      @keydown.down.prevent="openCalendar"
    />

    <div class="absolute right-1.5 flex items-center gap-0.5">
      <button
        v-if="clearable && modelValue && !disabled"
        type="button"
        class="rounded-md p-1 text-[#7B8292] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
        title="Limpar data"
        aria-label="Limpar data"
        @click="clearDate"
      >
        <X class="h-3.5 w-3.5" :stroke-width="2" />
      </button>
      <button
        type="button"
        :disabled="disabled"
        class="rounded-md p-1.5 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#1C3294] disabled:opacity-50"
        title="Abrir calendário"
        aria-label="Abrir calendário"
        @click="toggleCalendar"
      >
        <Calendar class="h-4 w-4" :stroke-width="1.8" />
      </button>
    </div>

    <Teleport to="body">
      <Transition name="popover-fade">
        <div
          v-if="isOpen"
          ref="popoverEl"
          data-modal-ignore
          class="modal-portal-popover z-[80] rounded-xl border border-[#DFE3EA] bg-white p-3 shadow-xl"
          :style="popoverStyle"
        >
          <div class="flex items-center justify-between gap-2 border-b border-[#ECEDF1] pb-2.5">
            <button
              type="button"
              class="rounded-lg p-1.5 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
              aria-label="Mês anterior"
              @click="pickingMonths ? (viewYear -= 1) : stepMonth(-1)"
            >
              <ChevronLeft class="h-4 w-4" :stroke-width="2" />
            </button>

            <button
              type="button"
              class="rounded-lg px-2.5 py-1 text-xs font-bold text-[#12151C] transition-colors hover:bg-[#ECEDF1] hover:text-[#1C3294]"
              @click="pickingMonths = !pickingMonths"
            >
              {{ pickingMonths ? viewYear : `${MONTH_NAMES[viewMonth - 1]} ${viewYear}` }}
            </button>

            <button
              type="button"
              class="rounded-lg p-1.5 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
              aria-label="Próximo mês"
              @click="pickingMonths ? (viewYear += 1) : stepMonth(1)"
            >
              <ChevronRight class="h-4 w-4" :stroke-width="2" />
            </button>
          </div>

          <div v-if="pickingMonths" class="mt-2.5 grid grid-cols-3 gap-1.5">
            <button
              v-for="(mLabel, idx) in MONTH_NAMES"
              :key="mLabel"
              type="button"
              class="rounded-lg px-2 py-2 text-xs font-semibold transition-colors"
              :class="
                viewMonth === idx + 1
                  ? 'bg-[#1C3294] text-white'
                  : 'text-[#12151C] hover:bg-[#ECEDF1]'
              "
              @click="selectMonthTile(idx + 1)"
            >
              {{ mLabel.slice(0, 3) }}
            </button>
          </div>

          <div v-else class="mt-2.5">
            <div class="grid grid-cols-7 gap-1 text-center">
              <span
                v-for="wd in WEEKDAYS"
                :key="wd"
                class="py-1 text-[10px] font-semibold uppercase tracking-wide text-[#7B8292]"
              >
                {{ wd }}
              </span>
            </div>

            <div class="mt-1 grid grid-cols-7 gap-1">
              <button
                v-for="cell in calendarCells"
                :key="cell.iso"
                type="button"
                class="font-mono-num flex h-8 w-full items-center justify-center rounded-lg text-xs transition-colors"
                :class="[
                  cell.isSelected
                    ? 'bg-[#1C3294] font-bold text-white shadow-sm'
                    : cell.isToday
                      ? 'bg-[#1C3294]/10 font-bold text-[#1C3294] ring-1 ring-[#1C3294]/30 hover:bg-[#1C3294]/15'
                      : cell.inMonth
                        ? 'text-[#12151C] hover:bg-[#ECEDF1]'
                        : 'text-[#9BA2B0] hover:bg-[#F4F5F7]',
                ]"
                @click="selectDay(cell.iso)"
              >
                {{ cell.day }}
              </button>
            </div>
          </div>

          <div class="mt-2.5 flex items-center justify-between border-t border-[#ECEDF1] pt-2">
            <button
              type="button"
              class="rounded-md px-2 py-1 text-xs font-semibold text-[#1C3294] transition-colors hover:bg-[#1C3294]/10"
              @click="selectToday"
            >
              Hoje
            </button>
            <div class="flex items-center gap-1">
              <button
                v-if="clearable && modelValue"
                type="button"
                class="rounded-md px-2 py-1 text-xs font-medium text-[#596070] transition-colors hover:bg-[#ECEDF1]"
                @click="clearDate"
              >
                Limpar
              </button>
              <button
                type="button"
                class="rounded-md px-2 py-1 text-xs font-medium text-[#596070] transition-colors hover:bg-[#ECEDF1]"
                @click="closeCalendar"
              >
                Fechar
              </button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>
