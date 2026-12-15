import { request } from '@/shared/api/client'

export interface AuthStatus {
  auth_enabled: boolean
  authenticated: boolean
  username: string | null
  env: 'local' | 'production'
}

export const authApi = {
  status(): Promise<AuthStatus> {
    return request<AuthStatus>('/auth/status')
  },
  login(username: string, password: string): Promise<AuthStatus> {
    return request<AuthStatus>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    })
  },
  logout(): Promise<AuthStatus> {
    return request<AuthStatus>('/auth/logout', {
      method: 'POST',
    })
  },
}
