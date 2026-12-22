<script setup lang="ts">
import { Eye, EyeOff, Lock } from '@lucide/vue'
import { ref } from 'vue'
import ArtechneLogo from '@/shared/components/ArtechneLogo.vue'
import { useAuthStore } from './authStore'

const authStore = useAuthStore()
const username = ref('')
const password = ref('')
const showPassword = ref(false)

async function submit() {
  if (!username.value.trim() || !password.value) return
  await authStore.login(username.value.trim(), password.value)
}
</script>

<template>
  <main
    class="relative flex min-h-dvh flex-col items-center justify-center bg-[#F4F5F7] px-4 py-10 text-[#12151C]"
  >
    <div aria-hidden="true" class="canvas-grain pointer-events-none fixed inset-0 z-0" />

    <section
      class="surface-card relative z-10 w-full max-w-sm rounded-2xl p-6 sm:p-7"
      aria-labelledby="login-heading"
    >
      <div class="flex items-center gap-3 border-b border-[#ECEDF1] pb-5">
        <ArtechneLogo variant="duotone" size-class="h-10 w-10 shrink-0" />
        <div class="leading-tight">
          <h1 id="login-heading" class="text-base font-bold tracking-tight text-[#12151C]">
            Artechne FlowFi
          </h1>
          <p class="mt-0.5 text-xs text-[#596070]">Acesso privado ao painel financeiro</p>
        </div>
      </div>

      <form class="mt-5 space-y-4" @submit.prevent="submit">
        <div
          v-if="authStore.error"
          role="alert"
          class="rounded-lg border border-[#B93131]/25 bg-[#FEF2F2] px-3.5 py-2.5 text-xs font-medium text-[#B93131]"
        >
          {{ authStore.error }}
        </div>

        <div>
          <label for="login-user" class="block text-xs font-semibold text-[#12151C]">
            Usuário
          </label>
          <input
            id="login-user"
            v-model="username"
            type="text"
            autocomplete="username"
            required
            autofocus
            placeholder="admin"
            class="mt-1.5 w-full rounded-lg border border-[#DFE3EA] bg-white px-3 py-2 text-base text-[#12151C] placeholder-[#7B8292] focus:border-[#1C3294] focus:outline-none sm:text-sm"
          />
        </div>

        <div>
          <label for="login-pass" class="block text-xs font-semibold text-[#12151C]">
            Senha
          </label>
          <div class="relative mt-1.5">
            <input
              id="login-pass"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              autocomplete="current-password"
              required
              placeholder="••••••••••••"
              class="no-native-password-reveal w-full rounded-lg border border-[#DFE3EA] bg-white py-2 pr-10 pl-3 text-base text-[#12151C] placeholder-[#7B8292] focus:border-[#1C3294] focus:outline-none sm:text-sm"
            />
            <button
              type="button"
              class="absolute inset-y-0 right-0 flex items-center rounded-r-lg px-3 text-[#596070] transition-colors hover:text-[#12151C] focus:outline-none focus-visible:text-[#1C3294] focus-visible:ring-2 focus-visible:ring-[#1C3294]/40"
              :aria-label="showPassword ? 'Ocultar senha' : 'Mostrar senha'"
              :aria-pressed="showPassword"
              :title="showPassword ? 'Ocultar senha' : 'Mostrar senha'"
              @click="showPassword = !showPassword"
            >
              <EyeOff v-if="showPassword" class="h-4 w-4" :stroke-width="1.8" />
              <Eye v-else class="h-4 w-4" :stroke-width="1.8" />
            </button>
          </div>
        </div>

        <button
          type="submit"
          :disabled="authStore.loading"
          class="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#142573] disabled:opacity-50"
        >
          <Lock class="h-4 w-4" :stroke-width="1.8" />
          {{ authStore.loading ? 'Validando acesso...' : 'Entrar no painel' }}
        </button>
      </form>
    </section>

    <footer class="relative z-10 mt-5 max-w-sm text-center text-xs leading-relaxed text-[#596070]">
      Artechne FlowFi: gestão financeira pessoal privada da Artechne para controle de contas,
      lançamentos, dashboards personalizáveis e backups locais.
    </footer>
  </main>
</template>
