<script setup lang="ts">
import { AlertCircle, CheckCircle2, Info, X } from '@lucide/vue'
import { useToastStore } from '../stores/toastStore'

const toastStore = useToastStore()
</script>

<template>
  <Teleport to="body">
    <div
      class="pointer-events-none fixed inset-x-3 bottom-4 z-[90] flex flex-col gap-2 sm:inset-x-auto sm:right-5 sm:bottom-5 sm:w-full sm:max-w-sm"
      role="region"
      aria-live="polite"
      aria-label="Notificações"
    >
      <TransitionGroup name="toast-pop">
        <div
          v-for="item in toastStore.items"
          :key="item.id"
          class="pointer-events-auto flex items-start gap-2.5 rounded-xl border bg-white px-3.5 py-3 shadow-lg"
          :class="
            item.tone === 'error'
              ? 'border-[#B93131]/30'
              : item.tone === 'info'
                ? 'border-[#1C3294]/25'
                : 'border-[#157A4B]/30'
          "
        >
          <CheckCircle2
            v-if="item.tone === 'success'"
            class="mt-0.5 h-4 w-4 shrink-0 text-[#157A4B]"
            :stroke-width="2"
          />
          <Info
            v-else-if="item.tone === 'info'"
            class="mt-0.5 h-4 w-4 shrink-0 text-[#1C3294]"
            :stroke-width="2"
          />
          <AlertCircle
            v-else
            class="mt-0.5 h-4 w-4 shrink-0 text-[#B93131]"
            :stroke-width="2"
          />

          <div class="min-w-0 flex-1">
            <p v-if="item.title" class="text-xs font-bold text-[#12151C]">{{ item.title }}</p>
            <p class="text-xs leading-relaxed font-medium text-[#12151C]">{{ item.message }}</p>
          </div>

          <button
            type="button"
            class="shrink-0 rounded-md p-1 text-[#596070] transition-colors hover:bg-[#ECEDF1] hover:text-[#12151C]"
            aria-label="Dispensar notificação"
            @click="toastStore.dismiss(item.id)"
          >
            <X class="h-3.5 w-3.5" :stroke-width="2" />
          </button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>
