import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { accountsApi, categoriesApi } from '../api'
import type { Account, Category, CategoryKind } from '../types'

export const useFinanceStore = defineStore('finance', () => {
  const accounts = ref<Account[]>([])
  const categories = ref<Category[]>([])
  const loadingMetadata = ref(false)
  const metadataError = ref<string | null>(null)

  const activeAccounts = computed(() => accounts.value.filter((a) => !a.is_archived))
  const activeCategories = computed(() => categories.value.filter((c) => !c.is_archived))

  const totalCurrentBalanceCents = computed(() =>
    activeAccounts.value.reduce((acc, item) => acc + item.current_balance_cents, 0),
  )

  const totalProjectedBalanceCents = computed(() =>
    activeAccounts.value.reduce((acc, item) => acc + item.projected_balance_cents, 0),
  )

  function categoriesByKind(kind: CategoryKind, includeArchived = false): Category[] {
    const source = includeArchived ? categories.value : activeCategories.value
    return source.filter((c) => c.kind === kind)
  }

  function parentCategoriesByKind(kind: CategoryKind): Category[] {
    return activeCategories.value.filter((c) => c.kind === kind && c.parent_id === null)
  }

  async function refreshAccounts(includeArchived = true): Promise<void> {
    accounts.value = await accountsApi.list(includeArchived)
  }

  async function refreshCategories(includeArchived = true): Promise<void> {
    categories.value = await categoriesApi.list(undefined, includeArchived)
  }

  async function loadMetadata(): Promise<void> {
    loadingMetadata.value = true
    metadataError.value = null
    try {
      const [accList, catList] = await Promise.all([
        accountsApi.list(true),
        categoriesApi.list(undefined, true),
      ])
      accounts.value = accList
      categories.value = catList
    } catch (err) {
      metadataError.value =
        err instanceof Error ? err.message : 'Falha ao carregar contas e categorias.'
    } finally {
      loadingMetadata.value = false
    }
  }

  return {
    accounts,
    categories,
    activeAccounts,
    activeCategories,
    loadingMetadata,
    metadataError,
    totalCurrentBalanceCents,
    totalProjectedBalanceCents,
    categoriesByKind,
    parentCategoriesByKind,
    refreshAccounts,
    refreshCategories,
    loadMetadata,
  }
})
