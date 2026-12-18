import { defineStore } from 'pinia'
import { ref } from 'vue'

export type WorkspaceSection = 'overview' | 'planning' | 'cards' | 'transactions'
export type WorkspaceDrawer = 'accounts' | 'categories' | 'backups' | null

export const useWorkspaceStore = defineStore('workspace', () => {
  const activeSection = ref<WorkspaceSection>('overview')
  const activeDrawer = ref<WorkspaceDrawer>(null)
  const dataVersion = ref(0)

  function setSection(section: WorkspaceSection) {
    activeSection.value = section
    activeDrawer.value = null
  }

  function openDrawer(drawer: Exclude<WorkspaceDrawer, null>) {
    activeDrawer.value = drawer
  }

  function closeDrawer() {
    activeDrawer.value = null
  }

  function notifyDataChanged() {
    dataVersion.value += 1
  }

  return {
    activeSection,
    activeDrawer,
    dataVersion,
    setSection,
    openDrawer,
    closeDrawer,
    notifyDataChanged,
  }
})
