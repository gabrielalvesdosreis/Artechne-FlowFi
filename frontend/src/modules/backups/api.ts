import { request } from '@/shared/api/client'
import type { BackupInfo, RestoreResult } from './types'

export const backupsApi = {
  list(): Promise<BackupInfo[]> {
    return request<BackupInfo[]>('/backups')
  },
  create(label?: string): Promise<BackupInfo> {
    return request<BackupInfo>('/backups', {
      method: 'POST',
      body: JSON.stringify({ label: label?.trim() || null }),
    })
  },
  downloadUrl(filename: string): string {
    return `/api/backups/${encodeURIComponent(filename)}/download`
  },
  restoreExisting(filename: string): Promise<RestoreResult> {
    return request<RestoreResult>(`/backups/${encodeURIComponent(filename)}/restore`, {
      method: 'POST',
    })
  },
  restoreUpload(file: File): Promise<RestoreResult> {
    const form = new FormData()
    form.append('file', file)
    return request<RestoreResult>('/backups/restore', {
      method: 'POST',
      body: form,
    })
  },
  remove(filename: string): Promise<void> {
    return request<void>(`/backups/${encodeURIComponent(filename)}`, {
      method: 'DELETE',
    })
  },
}
