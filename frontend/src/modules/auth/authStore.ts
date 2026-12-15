import { defineStore } from 'pinia'
import { ref } from 'vue'
import { ApiError, setUnauthorizedHandler } from '@/shared/api/client'
import { authApi } from './api'

export const useAuthStore = defineStore('auth', () => {
  const initialized = ref(false)
  const loading = ref(false)
  const authEnabled = ref(false)
  const authenticated = ref(false)
  const username = ref<string | null>(null)
  const env = ref<'local' | 'production'>('local')
  const error = ref<string | null>(null)

  setUnauthorizedHandler(() => {
    if (authEnabled.value) {
      authenticated.value = false
      username.value = null
      error.value = 'Sua sessão expirou. Entre novamente para continuar.'
    }
  })

  async function checkStatus(): Promise<void> {
    loading.value = true
    try {
      const status = await authApi.status()
      authEnabled.value = status.auth_enabled
      authenticated.value = status.authenticated
      username.value = status.username
      env.value = status.env
      error.value = null
    } catch (err) {
      error.value =
        err instanceof ApiError ? err.message : 'Não foi possível verificar o estado da sessão.'
    } finally {
      initialized.value = true
      loading.value = false
    }
  }

  async function login(inputUsername: string, inputPassword: string): Promise<boolean> {
    loading.value = true
    error.value = null
    try {
      const status = await authApi.login(inputUsername, inputPassword)
      authEnabled.value = status.auth_enabled
      authenticated.value = status.authenticated
      username.value = status.username
      env.value = status.env
      return status.authenticated
    } catch (err) {
      error.value = err instanceof ApiError ? err.message : 'Falha ao autenticar.'
      return false
    } finally {
      loading.value = false
    }
  }

  async function logout(): Promise<void> {
    loading.value = true
    try {
      const status = await authApi.logout()
      authEnabled.value = status.auth_enabled
      authenticated.value = status.authenticated
      username.value = status.username
      env.value = status.env
      error.value = null
    } finally {
      loading.value = false
    }
  }

  return {
    initialized,
    loading,
    authEnabled,
    authenticated,
    username,
    env,
    error,
    checkStatus,
    login,
    logout,
  }
})
