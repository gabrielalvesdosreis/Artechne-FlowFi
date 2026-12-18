import { defineStore } from 'pinia'
import { reactive, ref } from 'vue'

export type WorkspaceSection = 'overview' | 'planning' | 'cards' | 'transactions'
export type WorkspaceDrawer = 'accounts' | 'categories' | 'backups' | null

export const useWorkspaceStore = defineStore('workspace', () => {
  const activeSection = ref<WorkspaceSection>('overview')
  const activeDrawer = ref<WorkspaceDrawer>(null)
  const accountCreateTrigger = ref(0)
  const sectionVersions = reactive<Record<WorkspaceSection, number>>({
    overview: 0,
    planning: 0,
    cards: 0,
    transactions: 0,
  })

  function setSection(section: WorkspaceSection) {
    activeSection.value = section
    activeDrawer.value = null
  }

  function openDrawer(drawer: Exclude<WorkspaceDrawer, null>) {
    activeDrawer.value = drawer
  }

  function openCreateFirstAccount() {
    accountCreateTrigger.value += 1
    activeDrawer.value = 'accounts'
  }

  function closeDrawer() {
    activeDrawer.value = null
  }

  function markDirty(
    scopes: WorkspaceSection[] = ['overview', 'planning', 'cards', 'transactions'],
    excludeSource?: WorkspaceSection,
  ) {
    for (const scope of scopes) {
      if (scope !== excludeSource) {
        sectionVersions[scope] += 1
      }
    }
  }

  return {
    activeSection,
    activeDrawer,
    accountCreateTrigger,
    sectionVersions,
    setSection,
    openDrawer,
    openCreateFirstAccount,
    closeDrawer,
    markDirty,
  }
})
