<script setup lang="ts">
import { onMounted, ref } from 'vue'
import {
  DatabaseBackup,
  Download,
  Plus,
  RotateCcw,
  ShieldCheck,
  Trash2,
  Upload,
} from '@lucide/vue'
import EmptyState from '@/shared/components/EmptyState.vue'
import { ApiError } from '@/shared/api/client'
import { formatBytes } from '@/shared/utils/money'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import { backupsApi } from '../api'
import type { BackupInfo } from '../types'

const props = withDefaults(defineProps<{ embedded?: boolean }>(), { embedded: false })
const financeStore = useFinanceStore()

const backups = ref<BackupInfo[]>([])
const loading = ref(false)
const creating = ref(false)
const restoring = ref(false)
const labelInput = ref('')
const feedback = ref<{ tone: 'success' | 'error'; text: string } | null>(null)
const fileInputEl = ref<HTMLInputElement | null>(null)

function formatTimestamp(iso: string): string {
  return new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'short',
    timeStyle: 'medium',
  }).format(new Date(iso))
}

async function loadBackups() {
  loading.value = true
  try {
    backups.value = await backupsApi.list()
  } catch (err) {
    feedback.value = {
      tone: 'error',
      text: err instanceof ApiError ? err.message : 'Erro ao listar backups.',
    }
  } finally {
    loading.value = false
  }
}

async function handleCreateBackup() {
  creating.value = true
  feedback.value = null
  try {
    const created = await backupsApi.create(labelInput.value)
    labelInput.value = ''
    feedback.value = {
      tone: 'success',
      text: `Backup "${created.filename}" criado (${formatBytes(created.size_bytes)}).`,
    }
    await loadBackups()
  } catch (err) {
    feedback.value = {
      tone: 'error',
      text: err instanceof ApiError ? err.message : 'Falha ao criar backup.',
    }
  } finally {
    creating.value = false
  }
}

async function handleRestoreExisting(backup: BackupInfo) {
  if (
    !window.confirm(
      `Restaurar o banco a partir de "${backup.filename}"? Um snapshot de segurança (pre_restore) do estado atual será salvo antes.`,
    )
  ) {
    return
  }

  restoring.value = true
  feedback.value = null
  try {
    const result = await backupsApi.restoreExisting(backup.filename)
    await Promise.all([loadBackups(), financeStore.loadMetadata()])
    feedback.value = {
      tone: 'success',
      text: `Banco restaurado de "${result.restored_from}". Snapshot de segurança: ${result.safety_snapshot?.filename ?? 'não necessário'}.`,
    }
  } catch (err) {
    feedback.value = {
      tone: 'error',
      text: err instanceof ApiError ? err.message : 'Falha na restauração do backup.',
    }
  } finally {
    restoring.value = false
  }
}

async function handleFileSelected(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return

  if (
    !window.confirm(
      `Validar e restaurar o banco a partir de "${file.name}"? Um backup automático do estado atual será gerado antes.`,
    )
  ) {
    input.value = ''
    return
  }

  restoring.value = true
  feedback.value = null
  try {
    const result = await backupsApi.restoreUpload(file)
    await Promise.all([loadBackups(), financeStore.loadMetadata()])
    feedback.value = {
      tone: 'success',
      text: `Banco restaurado a partir de "${result.restored_from}".`,
    }
  } catch (err) {
    feedback.value = {
      tone: 'error',
      text: err instanceof ApiError ? err.message : 'Arquivo inválido ou incompatível.',
    }
  } finally {
    restoring.value = false
    input.value = ''
  }
}

async function handleDelete(backup: BackupInfo) {
  if (!window.confirm(`Excluir permanentemente o arquivo "${backup.filename}"?`)) return
  feedback.value = null
  try {
    await backupsApi.remove(backup.filename)
    backups.value = backups.value.filter((b) => b.filename !== backup.filename)
  } catch (err) {
    feedback.value = {
      tone: 'error',
      text: err instanceof ApiError ? err.message : 'Falha ao excluir backup.',
    }
  }
}

onMounted(() => {
  void loadBackups()
})
</script>

<template>
  <div class="space-y-6">
    <div v-if="!props.embedded" class="border-b border-[#DFE3EA] pb-4">
      <h1 class="text-2xl font-bold tracking-tight text-[#12151C]">Backups e Restauração</h1>
      <p class="mt-1 text-sm text-[#596070]">
        Snapshots consistentes do SQLite salvos localmente em <code class="font-mono-num">data/backups/</code> com validação de integridade.
      </p>
    </div>

    <div class="grid gap-4 lg:grid-cols-12">
      <div class="surface-card rounded-2xl p-5 lg:col-span-7">
        <h2 class="text-sm font-bold text-[#12151C]">Criar novo snapshot</h2>
        <p class="mt-0.5 text-xs text-[#596070]">
          Gera uma cópia completa a quente mesmo com o aplicativo em uso.
        </p>
        <div class="mt-4 flex flex-wrap gap-2.5">
          <input
            v-model="labelInput"
            type="text"
            maxlength="40"
            placeholder="Rótulo opcional (ex.: fechamento_dez)"
            class="min-w-[220px] flex-1 rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-sm text-[#12151C] placeholder-[#7B8292] focus:border-[#1C3294] focus:bg-white focus:outline-none"
          />
          <button
            type="button"
            :disabled="creating"
            class="inline-flex items-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-[#142573] disabled:opacity-50"
            @click="handleCreateBackup"
          >
            <Plus class="h-4 w-4" :stroke-width="2" />
            {{ creating ? 'Gerando...' : 'Gerar backup' }}
          </button>
        </div>
      </div>

      <div class="surface-card flex flex-col justify-between rounded-2xl p-5 lg:col-span-5">
        <div>
          <h2 class="text-sm font-bold text-[#12151C]">Restaurar de arquivo externo</h2>
          <p class="mt-1.5 flex items-start gap-2 text-xs text-[#596070]">
            <ShieldCheck class="mt-0.5 h-4 w-4 shrink-0 text-[#157A4B]" :stroke-width="1.8" />
            <span>
              Antes de substituir o banco, um snapshot <code class="font-mono-num">pre_restore</code> é salvo automaticamente.
            </span>
          </p>
        </div>
        <div class="mt-4">
          <input
            ref="fileInputEl"
            type="file"
            accept=".db"
            class="hidden"
            @change="handleFileSelected"
          />
          <button
            type="button"
            :disabled="restoring"
            class="inline-flex items-center gap-2 rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-4 py-2 text-sm font-medium text-[#12151C] transition-colors hover:bg-[#ECEDF1] disabled:opacity-50"
            @click="fileInputEl?.click()"
          >
            <Upload class="h-4 w-4 text-[#1C3294]" :stroke-width="1.8" />
            {{ restoring ? 'Restaurando...' : 'Selecionar arquivo .db' }}
          </button>
        </div>
      </div>
    </div>

    <p
      v-if="feedback"
      class="rounded-lg border px-4 py-3 text-sm"
      :class="
        feedback.tone === 'success'
          ? 'border-[#157A4B]/30 bg-[#157A4B]/10 text-[#157A4B]'
          : 'border-[#B93131]/30 bg-[#B93131]/10 text-[#B93131]'
      "
    >
      {{ feedback.text }}
    </p>

    <EmptyState
      v-if="!loading && backups.length === 0"
      :icon="DatabaseBackup"
      title="Nenhum backup gerado"
      description="Crie seu primeiro snapshot local acima para manter uma cópia segura do histórico."
    />

    <div v-else class="surface-card overflow-hidden rounded-2xl">
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-[#DFE3EA] text-left text-sm">
          <thead class="bg-[#FAFBFD] text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
            <tr>
              <th class="px-4 py-3">Arquivo</th>
              <th class="px-4 py-3">Criado em</th>
              <th class="px-4 py-3">Tamanho</th>
              <th class="px-4 py-3">Revisão</th>
              <th class="px-4 py-3">SHA-256</th>
              <th class="px-4 py-3 text-right">Ações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-[#ECEDF1]">
            <tr v-for="backup in backups" :key="backup.filename" class="hover:bg-[#FAFBFD]">
              <td class="font-mono-num px-4 py-3 text-xs text-[#12151C]">{{ backup.filename }}</td>
              <td class="font-mono-num whitespace-nowrap px-4 py-3 text-xs text-[#596070]">
                {{ formatTimestamp(backup.created_at) }}
              </td>
              <td class="font-mono-num whitespace-nowrap px-4 py-3 text-xs text-[#596070]">
                {{ formatBytes(backup.size_bytes) }}
              </td>
              <td class="px-4 py-3">
                <span class="font-mono-num rounded bg-[#ECEDF1] px-2 py-0.5 text-xs text-[#12151C]">
                  {{ backup.alembic_revision ?? 'n/d' }}
                </span>
              </td>
              <td class="font-mono-num px-4 py-3 text-xs text-[#596070]" :title="backup.sha256">
                {{ backup.sha256.slice(0, 12) }}...
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-right">
                <div class="inline-flex items-center gap-1">
                  <a
                    :href="backupsApi.downloadUrl(backup.filename)"
                    class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                    aria-label="Baixar arquivo"
                    title="Baixar .db"
                  >
                    <Download class="h-4 w-4" :stroke-width="1.8" />
                  </a>
                  <button
                    type="button"
                    :disabled="restoring"
                    class="rounded-lg p-1.5 text-[#596070] hover:bg-[#1C3294]/10 hover:text-[#1C3294] disabled:opacity-50"
                    aria-label="Restaurar este backup"
                    title="Restaurar este backup"
                    @click="handleRestoreExisting(backup)"
                  >
                    <RotateCcw class="h-4 w-4" :stroke-width="1.8" />
                  </button>
                  <button
                    type="button"
                    class="rounded-lg p-1.5 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                    aria-label="Excluir backup"
                    title="Excluir"
                    @click="handleDelete(backup)"
                  >
                    <Trash2 class="h-4 w-4" :stroke-width="1.8" />
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
