import { defineStore } from 'pinia'
import { ref } from 'vue'

export type ToastTone = 'success' | 'info' | 'error'

export interface ToastMessage {
  id: number
  tone: ToastTone
  message: string
  title?: string
}

let nextToastId = 1

export const useToastStore = defineStore('toast', () => {
  const items = ref<ToastMessage[]>([])

  function dismiss(id: number): void {
    items.value = items.value.filter((item) => item.id !== id)
  }

  function show(
    message: string,
    tone: ToastTone = 'success',
    title?: string,
    durationMs = 3400,
  ): number {
    const id = nextToastId++
    const next = [...items.value, { id, tone, message, title }]
    items.value = next.slice(-3)

    if (durationMs > 0 && typeof window !== 'undefined') {
      window.setTimeout(() => {
        dismiss(id)
      }, durationMs)
    }
    return id
  }

  function success(message: string, title?: string): number {
    return show(message, 'success', title, 3200)
  }

  function info(message: string, title?: string): number {
    return show(message, 'info', title, 3200)
  }

  function error(message: string, title?: string): number {
    return show(message, 'error', title, 4800)
  }

  return {
    items,
    show,
    success,
    info,
    error,
    dismiss,
  }
})
