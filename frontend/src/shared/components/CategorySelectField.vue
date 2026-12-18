<script setup lang="ts">
import { Check, Plus, X } from '@lucide/vue'
import { computed, nextTick, ref, watch } from 'vue'
import { categoriesApi } from '@/modules/finance/api'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import type { CategoryKind } from '@/modules/finance/types'
import { EXPENSE_COLOR_PALETTE } from '../constants/colors'
import { useToastStore } from '../stores/toastStore'

interface Props {
  modelValue: number | null
  kind: CategoryKind
  id?: string
  label?: string
  required?: boolean
  disabled?: boolean
  defaultColor?: string
  placeholder?: string
}

const props = withDefaults(defineProps<Props>(), {
  id: undefined,
  label: 'Categoria',
  required: true,
  disabled: false,
  defaultColor: undefined,
  placeholder: 'Selecione uma categoria',
})

const emit = defineEmits<{
  'update:modelValue': [value: number | null]
  created: [categoryId: number]
}>()

const financeStore = useFinanceStore()
const toastStore = useToastStore()

const creating = ref(false)
const savingNew = ref(false)
const inlineError = ref<string | null>(null)
const newName = ref('')
const newParentId = ref<number | null>(null)
const newColor = ref(
  props.defaultColor ?? (props.kind === 'income' ? '#157A4B' : '#1C3294'),
)
const nameInputEl = ref<HTMLInputElement | null>(null)

const orderedOptions = computed(() => {
  const source = financeStore.categoriesByKind(props.kind)
  const parents = source.filter((c) => c.parent_id === null)
  const childrenByParent = new Map<number, typeof source>()
  for (const cat of source) {
    if (cat.parent_id !== null) {
      const list = childrenByParent.get(cat.parent_id) ?? []
      list.push(cat)
      childrenByParent.set(cat.parent_id, list)
    }
  }

  const flat: Array<{ id: number; label: string }> = []
  for (const parent of parents) {
    flat.push({ id: parent.id, label: parent.name })
    for (const child of childrenByParent.get(parent.id) ?? []) {
      flat.push({ id: child.id, label: `${parent.name} > ${child.name}` })
    }
  }
  return flat
})

const parentCandidates = computed(() => financeStore.parentCategoriesByKind(props.kind))
const quickSwatches = computed(() => EXPENSE_COLOR_PALETTE.slice(0, 12))

watch(
  () => props.kind,
  () => {
    creating.value = false
    inlineError.value = null
    newParentId.value = null
    newColor.value = props.defaultColor ?? (props.kind === 'income' ? '#157A4B' : '#1C3294')
  },
)

function openInlineCreator() {
  inlineError.value = null
  newName.value = ''
  newParentId.value = null
  newColor.value = props.defaultColor ?? (props.kind === 'income' ? '#157A4B' : '#1C3294')
  creating.value = true
  void nextTick(() => nameInputEl.value?.focus())
}

function closeInlineCreator() {
  creating.value = false
  inlineError.value = null
}

function onSelectChange(event: Event) {
  const value = (event.target as HTMLSelectElement).value
  emit('update:modelValue', value ? Number(value) : null)
}

async function createInlineCategory() {
  const cleanName = newName.value.trim()
  if (!cleanName) {
    inlineError.value = 'Informe o nome da nova categoria.'
    return
  }

  savingNew.value = true
  inlineError.value = null
  try {
    const created = await categoriesApi.create({
      name: cleanName,
      kind: props.kind,
      parent_id: newParentId.value,
      color: newColor.value,
    })
    await financeStore.loadMetadata()
    emit('update:modelValue', created.id)
    emit('created', created.id)
    toastStore.success(`Categoria "${created.name}" criada e selecionada.`)
    creating.value = false
    newName.value = ''
    newParentId.value = null
  } catch (err) {
    inlineError.value =
      err instanceof Error ? err.message : 'Não foi possível criar a categoria.'
  } finally {
    savingNew.value = false
  }
}
</script>

<template>
  <div>
    <div class="flex items-center justify-between gap-2">
      <label :for="id" class="block text-xs font-semibold text-[#12151C]">
        {{ label }}
        <span v-if="required" class="text-[#B93131]" aria-hidden="true">*</span>
      </label>

      <button
        v-if="!disabled"
        type="button"
        class="inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-semibold text-[#1C3294] transition-colors hover:bg-[#1C3294]/10"
        @click="creating ? closeInlineCreator() : openInlineCreator()"
      >
        <X v-if="creating" class="h-3 w-3" :stroke-width="2" />
        <Plus v-else class="h-3 w-3" :stroke-width="2" />
        {{ creating ? 'Fechar' : 'Nova categoria' }}
      </button>
    </div>

    <select
      :id="id"
      :value="modelValue ?? ''"
      :required="required"
      :disabled="disabled"
      class="mt-1.5 w-full rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:outline-none disabled:bg-[#F4F5F7] sm:text-sm"
      @change="onSelectChange"
    >
      <option value="" disabled>{{ placeholder }}</option>
      <option v-for="cat in orderedOptions" :key="cat.id" :value="cat.id">
        {{ cat.label }}
      </option>
    </select>

    <p v-if="!creating && orderedOptions.length === 0" class="mt-1 text-[11px] text-[#596070]">
      Nenhuma categoria de {{ kind === 'income' ? 'receita' : 'despesa' }} ativa. Clique em
      "+ Nova categoria" para criar agora.
    </p>

    <Transition name="popover-fade">
      <div
        v-if="creating"
        class="mt-2 rounded-xl border border-[#1C3294]/25 bg-[#FAFBFD] p-3"
      >
        <p class="text-[11px] font-bold uppercase tracking-wider text-[#1C3294]">
          Nova categoria ({{ kind === 'income' ? 'Receita' : 'Despesa' }})
        </p>

        <div
          v-if="inlineError"
          role="alert"
          class="mt-2 rounded-lg border border-[#B93131]/25 bg-[#FEF2F2] px-2.5 py-1.5 text-xs font-medium text-[#B93131]"
        >
          {{ inlineError }}
        </div>

        <div class="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
          <input
            ref="nameInputEl"
            v-model="newName"
            type="text"
            maxlength="80"
            placeholder="Ex.: Supermercado, Software PJ"
            class="w-full rounded-lg border border-[#DFE3EA] bg-white px-3 py-1.5 text-base text-[#12151C] focus:border-[#1C3294] focus:outline-none sm:text-sm"
            @keydown.enter.prevent.stop="createInlineCategory"
          />
          <select
            v-model="newParentId"
            class="w-full rounded-lg border border-[#DFE3EA] bg-white px-3 py-1.5 text-base text-[#12151C] focus:border-[#1C3294] focus:outline-none sm:text-sm"
          >
            <option :value="null">Categoria principal</option>
            <option v-for="parent in parentCandidates" :key="parent.id" :value="parent.id">
              Subcategoria de: {{ parent.name }}
            </option>
          </select>
        </div>

        <div class="mt-2.5 flex flex-wrap items-center justify-between gap-2">
          <div class="flex flex-wrap items-center gap-1">
            <button
              v-for="swatch in quickSwatches"
              :key="swatch.hex"
              type="button"
              class="flex h-6 w-6 items-center justify-center rounded-md border transition-transform hover:scale-105"
              :class="newColor === swatch.hex ? 'border-[#12151C] ring-1 ring-[#12151C]' : 'border-black/10'"
              :style="{ backgroundColor: swatch.hex }"
              :title="swatch.name"
              :aria-label="swatch.name"
              @click="newColor = swatch.hex"
            >
              <Check
                v-if="newColor === swatch.hex"
                class="h-3 w-3 text-white"
                :stroke-width="2.5"
              />
            </button>
          </div>

          <div class="flex items-center gap-1.5">
            <button
              type="button"
              class="rounded-lg border border-[#DFE3EA] bg-white px-2.5 py-1 text-xs font-medium text-[#596070] hover:bg-[#ECEDF1]"
              @click="closeInlineCreator"
            >
              Fechar
            </button>
            <button
              type="button"
              :disabled="savingNew"
              class="rounded-lg bg-[#1C3294] px-3 py-1 text-xs font-semibold text-white hover:bg-[#142573] disabled:opacity-60"
              @click="createInlineCategory"
            >
              {{ savingNew ? 'Criando...' : 'Criar e usar' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </div>
</template>
