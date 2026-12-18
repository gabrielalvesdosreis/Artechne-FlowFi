import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { cardsApi } from './api'
import type { CardStatementsOverview, CreditCard } from './types'

export const useCardsStore = defineStore('cards', () => {
  const cards = ref<CreditCard[]>([])
  const activeCardId = ref<number | null>(null)
  const selectedMonth = ref<string | null>(null)
  const overview = ref<CardStatementsOverview | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  const activeCards = computed(() => cards.value.filter((c) => !c.is_archived))
  const activeCard = computed(
    () =>
      activeCards.value.find((c) => c.id === activeCardId.value) ??
      cards.value.find((c) => c.id === activeCardId.value) ??
      activeCards.value[0] ??
      null,
  )

  async function loadCards(includeArchived = false): Promise<void> {
    loading.value = true
    error.value = null
    try {
      const list = await cardsApi.list(includeArchived)
      cards.value = list
      const validIds = new Set(list.map((c) => c.id))
      if (activeCardId.value === null || !validIds.has(activeCardId.value)) {
        activeCardId.value = list.find((c) => !c.is_archived)?.id ?? list[0]?.id ?? null
        selectedMonth.value = null
      }
      if (activeCardId.value !== null) {
        overview.value = await cardsApi.getStatements(
          activeCardId.value,
          selectedMonth.value,
        )
        selectedMonth.value = overview.value.selected_month
      } else {
        overview.value = null
        selectedMonth.value = null
      }
    } catch (err) {
      error.value = err instanceof Error ? err.message : 'Erro ao carregar cartões de crédito.'
    } finally {
      loading.value = false
    }
  }

  async function selectCard(cardId: number, month?: string | null): Promise<void> {
    activeCardId.value = cardId
    if (month !== undefined) {
      selectedMonth.value = month
    } else {
      selectedMonth.value = null
    }
    loading.value = true
    error.value = null
    try {
      overview.value = await cardsApi.getStatements(cardId, selectedMonth.value)
      selectedMonth.value = overview.value.selected_month
    } catch (err) {
      error.value = err instanceof Error ? err.message : 'Erro ao carregar faturas do cartão.'
    } finally {
      loading.value = false
    }
  }

  async function selectMonth(month: string): Promise<void> {
    if (!activeCardId.value) return
    await selectCard(activeCardId.value, month)
  }

  async function refreshAll(): Promise<void> {
    await loadCards(false)
  }

  return {
    cards,
    activeCards,
    activeCard,
    activeCardId,
    selectedMonth,
    overview,
    loading,
    error,
    loadCards,
    selectCard,
    selectMonth,
    refreshAll,
  }
})
