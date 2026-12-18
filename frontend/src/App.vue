<script setup lang="ts">
import { onMounted } from 'vue'
import AppShell from '@/app/layouts/AppShell.vue'
import LoginView from '@/modules/auth/LoginView.vue'
import { useAuthStore } from '@/modules/auth/authStore'
import ArtechneLogo from '@/shared/components/ArtechneLogo.vue'
import ToastHost from '@/shared/components/ToastHost.vue'

const authStore = useAuthStore()

onMounted(() => {
  void authStore.checkStatus()
})
</script>

<template>
  <div
    v-if="!authStore.initialized"
    class="flex min-h-dvh items-center justify-center bg-[#F4F5F7] text-[#596070]"
  >
    <div class="flex items-center gap-3 text-sm font-medium">
      <ArtechneLogo variant="duotone" size-class="h-9 w-9 shrink-0" />
      <span>Verificando sessão...</span>
    </div>
  </div>

  <LoginView v-else-if="authStore.authEnabled && !authStore.authenticated" />

  <AppShell v-else>
    <RouterView />
  </AppShell>

  <ToastHost />
</template>
