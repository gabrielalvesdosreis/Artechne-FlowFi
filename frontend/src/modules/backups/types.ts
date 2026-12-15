export interface BackupInfo {
  filename: string
  size_bytes: number
  sha256: string
  created_at: string
  alembic_revision: string | null
}

export interface RestoreResult {
  restored_from: string
  safety_snapshot: BackupInfo | null
  schema_revision: string | null
}
