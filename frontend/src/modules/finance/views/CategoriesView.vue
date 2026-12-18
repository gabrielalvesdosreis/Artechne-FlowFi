<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Archive, ArchiveRestore, FolderTree, Pencil, Plus, Trash2 } from '@lucide/vue'
import BaseModal from '@/shared/components/BaseModal.vue'
import ColorPalettePicker from '@/shared/components/ColorPalettePicker.vue'
import EmptyState from '@/shared/components/EmptyState.vue'
import { ApiError } from '@/shared/api/client'
import { useToastStore } from '@/shared/stores/toastStore'
import { useWorkspaceStore } from '@/app/stores/workspaceStore'
import { categoriesApi } from '../api'
import { useFinanceStore } from '../stores/financeStore'
import type { Category, CategoryKind } from '../types'

interface CategoryGroup {
  parent: Category
  children: Category[]
}

const props = withDefaults(defineProps<{ embedded?: boolean }>(), { embedded: false })
const financeStore = useFinanceStore()
const workspaceStore = useWorkspaceStore()
const toastStore = useToastStore()

const showArchived = ref(false)
const modalOpen = ref(false)
const editing = ref<Category | null>(null)
const actionError = ref<string | null>(null)

const name = ref('')
const kind = ref<CategoryKind>('expense')
const parentId = ref<number | ''>('')
const color = ref('#B93131')
const saving = ref(false)
const formError = ref<string | null>(null)

function buildGroups(targetKind: CategoryKind): CategoryGroup[] {
  const list = financeStore.categories.filter(
    (c) => c.kind === targetKind && (showArchived.value || !c.is_archived),
  )
  const parents = list.filter((c) => c.parent_id === null)
  const childrenByParent = new Map<number, Category[]>()
  for (const cat of list) {
    if (cat.parent_id !== null) {
      const group = childrenByParent.get(cat.parent_id) ?? []
      group.push(cat)
      childrenByParent.set(cat.parent_id, group)
    }
  }
  return parents.map((parent) => ({
    parent,
    children: childrenByParent.get(parent.id) ?? [],
  }))
}

const expenseGroups = computed(() => buildGroups('expense'))
const incomeGroups = computed(() => buildGroups('income'))

const availableParents = computed(() =>
  financeStore
    .parentCategoriesByKind(kind.value)
    .filter((c) => c.id !== editing.value?.id),
)

onMounted(() => {
  void financeStore.ensureMetadataLoaded()
})

function openCreateModal(defaultKind: CategoryKind = 'expense', presetParentId: number | null = null) {
  editing.value = null
  name.value = ''
  kind.value = defaultKind
  parentId.value = presetParentId ?? ''
  color.value = defaultKind === 'expense' ? '#B93131' : '#157A4B'
  formError.value = null
  modalOpen.value = true
}

function openEditModal(category: Category) {
  editing.value = category
  name.value = category.name
  kind.value = category.kind
  parentId.value = category.parent_id ?? ''
  color.value = category.color
  formError.value = null
  modalOpen.value = true
}

async function handleSave() {
  formError.value = null
  if (!name.value.trim()) {
    formError.value = 'Informe o nome da categoria.'
    return
  }

  saving.value = true
  try {
    const resolvedParent = parentId.value === '' ? null : Number(parentId.value)
    if (editing.value) {
      await categoriesApi.update(editing.value.id, {
        name: name.value.trim(),
        parent_id: resolvedParent,
        color: color.value,
      })
      toastStore.success('Categoria atualizada.')
    } else {
      await categoriesApi.create({
        name: name.value.trim(),
        kind: kind.value,
        parent_id: resolvedParent,
        color: color.value,
      })
      toastStore.success('Categoria criada.')
    }
    await financeStore.refreshCategories(true)
    workspaceStore.markDirty(['overview', 'planning', 'cards', 'transactions'])
    modalOpen.value = false
  } catch (err) {
    formError.value = err instanceof ApiError ? err.message : 'Falha ao salvar categoria.'
  } finally {
    saving.value = false
  }
}

async function toggleArchive(category: Category) {
  actionError.value = null
  try {
    await categoriesApi.update(category.id, { is_archived: !category.is_archived })
    await financeStore.refreshCategories(true)
    workspaceStore.markDirty(['overview', 'planning', 'cards', 'transactions'])
    toastStore.success(category.is_archived ? 'Categoria reativada.' : 'Categoria arquivada.')
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao atualizar categoria.'
  }
}

async function handleDelete(category: Category) {
  actionError.value = null
  if (!window.confirm(`Excluir a categoria "${category.name}"?`)) return
  try {
    await categoriesApi.remove(category.id)
    await financeStore.refreshCategories(true)
    workspaceStore.markDirty(['overview', 'planning', 'cards', 'transactions'])
    toastStore.success('Categoria excluída.')
  } catch (err) {
    actionError.value = err instanceof ApiError ? err.message : 'Erro ao excluir categoria.'
  }
}
</script>

<template>
  <div class="space-y-6">
    <div
      class="flex flex-wrap items-end gap-4"
      :class="props.embedded ? 'justify-end' : 'justify-between border-b border-[#DFE3EA] pb-4'"
    >
      <div v-if="!props.embedded">
        <h1 class="text-2xl font-bold tracking-tight text-[#12151C]">Categorias e Subcategorias</h1>
        <p class="mt-1 text-sm text-[#596070]">
          Organize receitas e despesas em até dois níveis para filtros e análises detalhadas.
        </p>
      </div>
      <div class="flex items-center gap-4">
        <label class="flex cursor-pointer items-center gap-2 text-sm text-[#596070]">
          <input
            v-model="showArchived"
            type="checkbox"
            class="h-4 w-4 rounded border-[#DFE3EA]"
          />
          Mostrar arquivadas
        </label>
      </div>
    </div>

    <p
      v-if="actionError"
      class="rounded-lg border border-[#A16207]/30 bg-[#A16207]/10 px-4 py-3 text-sm text-[#A16207]"
    >
      {{ actionError }}
    </p>

    <div class="grid gap-6 lg:grid-cols-2">
      <section
        v-for="section in [
          { title: 'Despesas', kind: 'expense' as const, groups: expenseGroups, accent: 'text-[#B93131]' },
          { title: 'Receitas', kind: 'income' as const, groups: incomeGroups, accent: 'text-[#157A4B]' },
        ]"
        :key="section.kind"
        class="surface-card rounded-2xl p-5"
      >
        <div class="mb-4 flex items-center justify-between border-b border-[#ECEDF1] pb-3">
          <h2 class="text-base font-bold" :class="section.accent">{{ section.title }}</h2>
          <button
            type="button"
            class="inline-flex items-center gap-1 rounded-lg bg-[#ECEDF1] px-2.5 py-1 text-xs font-semibold text-[#12151C] hover:bg-[#E4E7EE]"
            @click="openCreateModal(section.kind)"
          >
            <Plus class="h-3.5 w-3.5" :stroke-width="2" />
            Adicionar
          </button>
        </div>

        <EmptyState
          v-if="section.groups.length === 0"
          :icon="FolderTree"
          :title="`Nenhuma categoria de ${section.title.toLowerCase()}`"
          description="Adicione categorias principais e subcategorias para classificar seus lançamentos."
        />

        <div v-else class="divide-y divide-[#ECEDF1]">
          <div
            v-for="group in section.groups"
            :key="group.parent.id"
            class="py-3 first:pt-1 last:pb-1"
            :class="{ 'opacity-60': group.parent.is_archived }"
          >
            <div class="flex items-center justify-between gap-2">
              <div class="flex min-w-0 items-center gap-2.5">
                <span
                  class="h-2.5 w-2.5 shrink-0 rounded-full"
                  :style="{ backgroundColor: group.parent.color }"
                />
                <span class="break-words text-sm font-semibold text-[#12151C]">{{ group.parent.name }}</span>
                <span
                  v-if="group.parent.is_archived"
                  class="shrink-0 rounded bg-[#ECEDF1] px-1.5 py-0.5 text-[11px] text-[#596070]"
                >
                  Arquivada
                </span>
              </div>
              <div class="flex items-center gap-1">
                <button
                  type="button"
                  class="rounded-lg px-2 py-1 text-xs font-medium text-[#1C3294] hover:bg-[#1C3294]/10"
                  title="Nova subcategoria"
                  @click="openCreateModal(section.kind, group.parent.id)"
                >
                  + Sub
                </button>
                <button
                  type="button"
                  class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                  aria-label="Editar categoria"
                  @click="openEditModal(group.parent)"
                >
                  <Pencil class="h-3.5 w-3.5" :stroke-width="1.8" />
                </button>
                <button
                  type="button"
                  class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                  aria-label="Arquivar categoria"
                  @click="toggleArchive(group.parent)"
                >
                  <ArchiveRestore v-if="group.parent.is_archived" class="h-3.5 w-3.5" :stroke-width="1.8" />
                  <Archive v-else class="h-3.5 w-3.5" :stroke-width="1.8" />
                </button>
                <button
                  type="button"
                  class="rounded-lg p-1.5 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                  aria-label="Excluir categoria"
                  @click="handleDelete(group.parent)"
                >
                  <Trash2 class="h-3.5 w-3.5" :stroke-width="1.8" />
                </button>
              </div>
            </div>

            <div v-if="group.children.length" class="mt-2 space-y-1 border-l border-[#DFE3EA] pl-4">
              <div
                v-for="sub in group.children"
                :key="sub.id"
                class="flex items-center justify-between rounded-lg px-2 py-1 text-sm hover:bg-[#FAFBFD]"
                :class="{ 'opacity-60': sub.is_archived }"
              >
                <div class="flex items-center gap-2">
                  <span class="h-2 w-2 rounded-full" :style="{ backgroundColor: sub.color }" />
                  <span class="text-[#12151C]">{{ sub.name }}</span>
                </div>
                <div class="flex items-center gap-1">
                  <button
                    type="button"
                    class="rounded-lg p-1 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                    aria-label="Editar subcategoria"
                    @click="openEditModal(sub)"
                  >
                    <Pencil class="h-3.5 w-3.5" :stroke-width="1.8" />
                  </button>
                  <button
                    type="button"
                    class="rounded-lg p-1 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                    aria-label="Arquivar subcategoria"
                    @click="toggleArchive(sub)"
                  >
                    <ArchiveRestore v-if="sub.is_archived" class="h-3.5 w-3.5" :stroke-width="1.8" />
                    <Archive v-else class="h-3.5 w-3.5" :stroke-width="1.8" />
                  </button>
                  <button
                    type="button"
                    class="rounded-lg p-1 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                    aria-label="Excluir subcategoria"
                    @click="handleDelete(sub)"
                  >
                    <Trash2 class="h-3.5 w-3.5" :stroke-width="1.8" />
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>

    <BaseModal
      :open="modalOpen"
      :title="editing ? 'Editar categoria' : 'Nova categoria'"
      @close="modalOpen = false"
    >
      <form class="space-y-4" @submit.prevent="handleSave">
        <div v-if="!editing" class="grid grid-cols-2 gap-1 rounded-xl bg-[#ECEDF1] p-1">
          <button
            type="button"
            class="rounded-lg py-2 text-sm font-semibold transition-colors"
            :class="
              kind === 'expense'
                ? 'bg-white text-[#B93131] shadow-xs'
                : 'text-[#596070] hover:text-[#12151C]'
            "
            @click="kind = 'expense'; parentId = ''"
          >
            Despesa
          </button>
          <button
            type="button"
            class="rounded-lg py-2 text-sm font-semibold transition-colors"
            :class="
              kind === 'income'
                ? 'bg-white text-[#157A4B] shadow-xs'
                : 'text-[#596070] hover:text-[#12151C]'
            "
            @click="kind = 'income'; parentId = ''"
          >
            Receita
          </button>
        </div>

        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">Nome</label>
          <input
            v-model="name"
            type="text"
            maxlength="120"
            required
            placeholder="Ex.: Alimentação, Moradia, Salário"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
          />
        </div>

        <div>
          <label class="mb-1.5 block text-xs font-semibold text-[#596070]">
            Categoria pai opcional (para criar subcategoria)
          </label>
          <select
            v-model="parentId"
            class="w-full rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3 py-2 text-base text-[#12151C] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
          >
            <option value="">Categoria principal</option>
            <option v-for="parent in availableParents" :key="parent.id" :value="parent.id">
              {{ parent.name }}
            </option>
          </select>
        </div>

        <ColorPalettePicker v-model="color" label="Cor da categoria" />

        <p
          v-if="formError"
          class="rounded-lg border border-[#B93131]/30 bg-[#B93131]/10 px-3.5 py-2 text-sm text-[#B93131]"
        >
          {{ formError }}
        </p>

        <div class="flex justify-end gap-2.5 pt-2">
          <button
            type="button"
            class="rounded-lg border border-[#DFE3EA] bg-white px-4 py-2 text-sm font-medium text-[#596070] hover:bg-[#ECEDF1]"
            @click="modalOpen = false"
          >
            Cancelar
          </button>
          <button
            type="submit"
            :disabled="saving"
            class="rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white hover:bg-[#142573] disabled:opacity-50"
          >
            {{ saving ? 'Salvando...' : editing ? 'Salvar' : 'Criar categoria' }}
          </button>
        </div>
      </form>
    </BaseModal>
  </div>
</template>
