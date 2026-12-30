/** Shared data shapes — mirrors docs/CONTRACT.md §3–§5 and docs/CONTRACT_V2.md §2/§5. */

export type PageKey = 'home' | 'projects' | 'project-new' | 'project-detail' | 'tool-separate' | 'tool-voice' | 'tool-train' | 'tool-mixer' | 'settings'

export type StemKind = 'instrumental' | 'vocals' | 'speaker' | 'chorus' | 'converted'

export interface Stem {
  id: string
  kind: StemKind
  label: string
  rel: string
  duration: number | null
  sample_rate: number | null
  channels: number | null
  source_stem_id: string | null
  model_id: string | null
  checkpoint_id: string | null
  model_label: string | null
  created_at?: string
}

export interface SourceInfo {
  filename: string
  rel: string
  duration: number | null
  sample_rate: number | null
  channels: number | null
  format: string | null
  size: number | null
  /** v0.2.4: relative cover image inside the project dir (e.g. `cover.jpg`); absent/null = no embedded cover. */
  cover?: string | null
}

export interface SeparationOptions {
  vocal_model: 'hq3' | 'kim' | 'karaoke'
  dereverb: boolean
  denoise: boolean
  multi_singer: boolean
}

export interface Project {
  id: string
  name: string
  created_at?: string
  updated_at?: string
  state: 'imported' | 'separated'
  ephemeral?: boolean
  source?: SourceInfo | null
  options?: Partial<SeparationOptions> | null
  stems: Stem[]
}

export interface Checkpoint {
  id: string
  label: string
  epoch?: number | null
  step?: number | null
  filename?: string
  rel?: string
  preview_rel: string | null
  preview_duration?: number | null
}

export interface Model {
  id: string
  dir?: string
  name: string
  source?: 'trained' | 'imported' | string
  checkpoints: Checkpoint[]
  active_checkpoint_id: string | null
  index_rel?: string | null
  created_at?: string
  params?: {
    sample_rate?: number
    f0_method?: string
    [key: string]: unknown
  }
}

export interface EngineUvr {
  ok: boolean
  python?: string
  message?: string
  models?: Record<string, boolean>
  aux?: boolean
}

export interface EngineRvc {
  ok: boolean
  dir?: string
  python?: string
  message?: string
  pretraineds?: Record<string, boolean>
}

export interface EngineDiarization {
  ok: boolean
  message?: string
  num_speakers?: number
}

export interface DepItem {
  id: string
  label?: string
  module?: string
  size_mb?: number
  filename?: string
  dest?: string
  kind?: string
  urls?: unknown
}

export interface AppSettings {
  uvr_python?: string
  rvc_dir?: string
  rvc_python?: string
  uvr_models_dir?: string
  rvc_models_dir?: string
  ffmpeg?: string
  /** v0.2.6 UI language: 'zh' (default) | 'en' */
  language?: 'zh' | 'en' | string
  [key: string]: string | undefined
}

export type JobStatus = 'queued' | 'running' | 'done' | 'error'

export interface JobSummary {
  id: string
  task: string
  project_id?: string | null
  model_id?: string | null
  ephemeral?: boolean
  status: JobStatus
  progress: number
  stage?: string
  message?: string
  error?: string | null
  created_at?: string
  updated_at?: string
}

export interface Job extends JobSummary {
  log: string[]
  result: Record<string, unknown> | null
  error: string | null
}

export interface AppState {
  version?: string
  platform?: string
  workspace?: string
  engines: {
    uvr: EngineUvr
    rvc: EngineRvc
    diarization: EngineDiarization
    error?: string
  }
  deps: DepItem[]
  models: Model[]
  projects: Project[]
  pending_deletions?: string[]
  active_project_id: string | null
  settings: AppSettings
  recent_jobs: JobSummary[]
  task_errors?: Record<string, string>
  tasks?: string[]
}

export interface AudioPayload {
  b64: string
  peaks: number[]
  duration: number
  format?: string
}

export type ToastKind = 'success' | 'error' | 'info' | 'warning'

export interface ToastItem {
  id: number
  kind: ToastKind
  message: string
  detail?: string
}

/* ------------------------------------------------------------ v0.2 additions */

export interface RuntimeInfo {
  python_found: boolean
  python?: string
  app_dir?: string
  data_dir?: string
  engines_dir?: string
  setup_script?: string
  platform?: string
  [key: string]: unknown
}

export interface SetupStatus {
  state: 'idle' | 'running' | 'done' | 'error'
  tail?: string
}

export interface ConvertFileResult {
  path: string
  rel?: string
  duration?: number
  /** v0.2.1: tone name (backend `convert_file` result label); old results may contain "源 → 音色". */
  label?: string
  /** Source vocal display name (for secondary line, not the main title). */
  source_name?: string
  model_label?: string
  checkpoint_label?: string
  /** v0.2.1 de-electric post-processing info. */
  de_electric?: boolean
  de_electric_segments?: number
  de_electric_error?: string
  /** v0.2.3 清晰人声（去闷/提亮）info. */
  de_muffle?: boolean
  de_muffle_error?: string
}

export interface CleanupResult {
  deleted: number
}

/** A source file uploaded into the workspace for the standalone mixer tool. */
export interface ToolMixerFile {
  id: string
  path: string
  name: string
  size?: number
  addedAt?: string
}
