<script setup lang="ts">
import { onMounted, ref } from 'vue'
import {
  BookOpen,
  ChevronDown,
  ChevronUp,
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
import { useToastStore } from '@/shared/stores/toastStore'
import { formatBytes } from '@/shared/utils/money'
import { useWorkspaceStore } from '@/app/stores/workspaceStore'
import { useCardsStore } from '@/modules/cards/cardsStore'
import { useFinanceStore } from '@/modules/finance/stores/financeStore'
import { usePlanningStore } from '@/modules/planning/planningStore'
import { backupsApi } from '../api'
import type { BackupInfo } from '../types'

const props = withDefaults(defineProps<{ embedded?: boolean }>(), { embedded: false })
const financeStore = useFinanceStore()
const planningStore = usePlanningStore()
const cardsStore = useCardsStore()
const workspaceStore = useWorkspaceStore()
const toastStore = useToastStore()

const backups = ref<BackupInfo[]>([])
const loading = ref(false)
const creating = ref(false)
const restoring = ref(false)
const labelInput = ref('')
const guideOpen = ref(true)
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

async function syncWorkspaceAfterRestore() {
  await Promise.all([
    loadBackups(),
    financeStore.loadMetadata(),
    planningStore.refreshAll(),
    cardsStore.loadCards(false),
  ])
  workspaceStore.markDirty(['overview', 'planning', 'cards', 'transactions'])
}

async function handleCreateBackup() {
  creating.value = true
  feedback.value = null
  try {
    const created = await backupsApi.create(labelInput.value)
    labelInput.value = ''
    feedback.value = {
      tone: 'success',
      text: `Cópia de segurança "${created.filename}" salva (${formatBytes(created.size_bytes)}).`,
    }
    toastStore.success('Backup gerado com sucesso.')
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
      `Restaurar seus dados a partir de "${backup.filename}"? Antes da troca, uma cópia automática de segurança do estado atual será salva.`,
    )
  ) {
    return
  }

  restoring.value = true
  feedback.value = null
  try {
    const result = await backupsApi.restoreExisting(backup.filename)
    await syncWorkspaceAfterRestore()
    feedback.value = {
      tone: 'success',
      text: `Dados restaurados de "${result.restored_from}". Cópia prévia salva como ${result.safety_snapshot?.filename ?? 'backup automático'}.`,
    }
    toastStore.success('Banco de dados restaurado.')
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
      `Validar e restaurar os dados a partir do arquivo "${file.name}"? Uma cópia de segurança do estado atual será gerada automaticamente antes.`,
    )
  ) {
    input.value = ''
    return
  }

  restoring.value = true
  feedback.value = null
  try {
    const result = await backupsApi.restoreUpload(file)
    await syncWorkspaceAfterRestore()
    feedback.value = {
      tone: 'success',
      text: `Dados restaurados a partir de "${result.restored_from}".`,
    }
    toastStore.success('Backup externo restaurado.')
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
    toastStore.success('Backup excluído.')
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
  <div class="space-y-5 sm:space-y-6">
    <div v-if="!props.embedded" class="border-b border-[#DFE3EA] pb-4">
      <h1 class="break-words text-xl font-bold tracking-tight text-[#12151C] sm:text-2xl">
        Backups e Restauração
      </h1>
      <p class="mt-1 text-sm text-[#596070]">
        Cópias locais do seu banco financeiro salvas em <code class="font-mono-num">data/backups/</code> com verificação de integridade.
      </p>
    </div>

    <section class="surface-card rounded-2xl p-4 sm:p-5">
      <button
        type="button"
        class="flex w-full items-center justify-between gap-3 text-left"
        @click="guideOpen = !guideOpen"
      >
        <span class="flex items-center gap-2 text-sm font-bold text-[#12151C]">
          <BookOpen class="h-4 w-4 shrink-0 text-[#1C3294]" :stroke-width="1.8" />
          Para que serve e como usar os backups
        </span>
        <ChevronUp v-if="guideOpen" class="h-4 w-4 shrink-0 text-[#596070]" :stroke-width="1.8" />
        <ChevronDown v-else class="h-4 w-4 shrink-0 text-[#596070]" :stroke-width="1.8" />
      </button>

      <div v-if="guideOpen" class="mt-4 grid gap-3 border-t border-[#ECEDF1] pt-4 text-xs leading-relaxed text-[#596070] sm:grid-cols-3">
        <div class="rounded-xl border border-[#ECEDF1] bg-[#FAFBFD] p-3.5">
          <p class="font-bold text-[#12151C]">1. O que fica salvo</p>
          <p class="mt-1">
            Cada backup cria um arquivo único <code class="font-mono-num">.db</code> contendo suas
            contas, cartões, faturas, lançamentos, salário, categorias e layouts de dashboards.
          </p>
        </div>

        <div class="rounded-xl border border-[#ECEDF1] bg-[#FAFBFD] p-3.5">
          <p class="font-bold text-[#12151C]">2. Quando gerar e baixar</p>
          <p class="mt-1">
            Gere uma cópia após fechar o mês ou antes de grandes alterações. Use o ícone de
            <strong>baixar (.db)</strong> na lista para guardar também no seu computador ou nuvem pessoal.
          </p>
        </div>

        <div class="rounded-xl border border-[#ECEDF1] bg-[#FAFBFD] p-3.5">
          <p class="font-bold text-[#12151C]">3. Restauração sem risco</p>
          <p class="mt-1">
            Você pode voltar para qualquer cópia salva aqui ou enviar um <code class="font-mono-num">.db</code>
            externo. Antes de aplicar, salvamos uma cópia automática do estado atual para retorno seguro.
          </p>
        </div>
      </div>
    </section>

    <div class="grid gap-4 lg:grid-cols-12">
      <div class="surface-card rounded-2xl p-4 sm:p-5 lg:col-span-7">
        <h2 class="text-sm font-bold text-[#12151C]">Criar nova cópia de segurança</h2>
        <p class="mt-0.5 text-xs text-[#596070]">
          Gera uma cópia completa dos seus dados mesmo com o sistema aberto e em uso.
        </p>
        <div class="mt-4 flex flex-col gap-2.5 sm:flex-row">
          <input
            v-model="labelInput"
            type="text"
            maxlength="40"
            placeholder="Nome opcional (ex.: fechamento_dezembro)"
            class="min-w-0 flex-1 rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-3.5 py-2 text-base text-[#12151C] placeholder-[#7B8292] focus:border-[#1C3294] focus:bg-white focus:outline-none sm:text-sm"
          />
          <button
            type="button"
            :disabled="creating"
            class="inline-flex min-h-[40px] shrink-0 items-center justify-center gap-2 rounded-lg bg-[#1C3294] px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-[#142573] disabled:opacity-50"
            @click="handleCreateBackup"
          >
            <Plus class="h-4 w-4" :stroke-width="2" />
            {{ creating ? 'Gerando...' : 'Gerar backup' }}
          </button>
        </div>
      </div>

      <div class="surface-card flex flex-col justify-between rounded-2xl p-4 sm:p-5 lg:col-span-5">
        <div>
          <h2 class="text-sm font-bold text-[#12151C]">Restaurar de arquivo externo</h2>
          <p class="mt-1.5 flex items-start gap-2 text-xs text-[#596070]">
            <ShieldCheck class="mt-0.5 h-4 w-4 shrink-0 text-[#157A4B]" :stroke-width="1.8" />
            <span>
              Antes de substituir os dados atuais, uma cópia automática de proteção é salva na lista abaixo.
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
            class="inline-flex min-h-[40px] w-full items-center justify-center gap-2 rounded-lg border border-[#DFE3EA] bg-[#FAFBFD] px-4 py-2 text-sm font-medium text-[#12151C] transition-colors hover:bg-[#ECEDF1] disabled:opacity-50 sm:w-auto"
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
      description="Crie sua primeira cópia de segurança acima para proteger seu histórico financeiro."
    />

    <div v-else class="surface-card overflow-hidden rounded-2xl">
      <div class="divide-y divide-[#ECEDF1] md:hidden">
        <article
          v-for="backup in backups"
          :key="`mob-bk-${backup.filename}`"
          class="space-y-2 p-4 text-xs"
        >
          <p class="font-mono-num break-all font-semibold text-[#12151C]">{{ backup.filename }}</p>
          <div class="flex flex-wrap items-center gap-2 text-[#596070]">
            <span class="font-mono-num">{{ formatTimestamp(backup.created_at) }}</span>
            <span>·</span>
            <span class="font-mono-num">{{ formatBytes(backup.size_bytes) }}</span>
            <span class="font-mono-num rounded bg-[#ECEDF1] px-1.5 py-0.5 text-[11px] text-[#12151C]">
              v{{ backup.alembic_revision ?? 'n/d' }}
            </span>
          </div>
          <div class="flex items-center justify-between pt-1">
            <span class="font-mono-num text-[11px] text-[#7B8292]">
              SHA: {{ backup.sha256.slice(0, 12) }}...
            </span>
            <div class="flex items-center gap-1">
              <a
                :href="backupsApi.downloadUrl(backup.filename)"
                class="rounded-lg p-1.5 text-[#596070] hover:bg-[#ECEDF1] hover:text-[#12151C]"
                aria-label="Baixar arquivo"
              >
                <Download class="h-4 w-4" :stroke-width="1.8" />
              </a>
              <button
                type="button"
                :disabled="restoring"
                class="rounded-lg p-1.5 text-[#596070] hover:bg-[#1C3294]/10 hover:text-[#1C3294] disabled:opacity-50"
                aria-label="Restaurar este backup"
                @click="handleRestoreExisting(backup)"
              >
                <RotateCcw class="h-4 w-4" :stroke-width="1.8" />
              </button>
              <button
                type="button"
                class="rounded-lg p-1.5 text-[#596070] hover:bg-[#B93131]/10 hover:text-[#B93131]"
                aria-label="Excluir backup"
                @click="handleDelete(backup)"
              >
                <Trash2 class="h-4 w-4" :stroke-width="1.8" />
              </button>
            </div>
          </div>
        </article>
      </div>

      <div class="hidden overflow-x-auto md:block">
        <table class="min-w-full divide-y divide-[#DFE3EA] text-left text-sm">
          <thead class="bg-[#FAFBFD] text-[11px] font-semibold uppercase tracking-wider text-[#596070]">
            <tr>
              <th class="px-4 py-3">Arquivo</th>
              <th class="px-4 py-3">Criado em</th>
              <th class="px-4 py-3">Tamanho</th>
              <th class="px-4 py-3">Versão</th>
              <th class="px-4 py-3">Assinatura SHA-256</th>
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
