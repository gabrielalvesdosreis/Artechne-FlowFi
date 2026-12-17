<script setup lang="ts">
import { Check, Pipette } from '@lucide/vue'
import { computed } from 'vue'
import { EXPENSE_COLOR_PALETTE } from '../constants/colors'

interface Props {
  modelValue: string
  label?: string
}

const props = withDefaults(defineProps<Props>(), {
  label: 'Cor de identificação',
})

const emit = defineEmits<{
  'update:modelValue': [hex: string]
}>()

const normalizedValue = computed(() => props.modelValue.toUpperCase())
const selectedName = computed(
  () =>
    EXPENSE_COLOR_PALETTE.find((c) => c.hex.toUpperCase() === normalizedValue.value)?.name ??
    'Cor personalizada',
)

function onCustomColor(event: Event) {
  const target = event.target as HTMLInputElement
  if (target.value) {
    emit('update:modelValue', target.value.toUpperCase())
  }
}
</script>

<template>
  <div>
    <div class="flex items-center justify-between gap-2">
      <span class="block text-xs font-semibold text-[#12151C]">{{ label }}</span>
      <span class="font-mono-num text-[11px] text-[#596070]">
        {{ selectedName }} ({{ normalizedValue }})
      </span>
    </div>

    <div class="mt-2 flex flex-wrap items-center gap-1.5">
      <button
        v-for="item in EXPENSE_COLOR_PALETTE"
        :key="item.hex"
        type="button"
        class="relative flex h-7 w-7 items-center justify-center rounded-lg border transition-transform hover:scale-105"
        :class="
          normalizedValue === item.hex.toUpperCase()
            ? 'border-[#12151C] ring-2 ring-[#12151C]/25'
            : 'border-black/10'
        "
        :style="{ backgroundColor: item.hex }"
        :title="item.name"
        :aria-label="item.name"
        @click="emit('update:modelValue', item.hex)"
      >
        <Check
          v-if="normalizedValue === item.hex.toUpperCase()"
          class="h-3.5 w-3.5 text-white drop-shadow-sm"
          :stroke-width="2.5"
        />
      </button>

      <label
        class="inline-flex h-7 cursor-pointer items-center gap-1 rounded-lg border border-[#DFE3EA] bg-white px-2 text-[11px] font-medium text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
        title="Escolher outra cor personalizada"
      >
        <Pipette class="h-3.5 w-3.5" :stroke-width="1.8" />
        Outra
        <input
          type="color"
          class="sr-only"
          :value="modelValue"
          @input="onCustomColor"
        />
      </label>
    </div>
  </div>
</template>
