/**
 * TypeScript type definitions for the Agentic Video Editor frontend.
 * Mirrors the backend schema types for consistency.
 */

export type ToneType = 'technical' | 'beginner' | 'conversational' | 'formal' | 'humorous';

export type SceneStatus = 
  | 'pending'
  | 'script_generated'
  | 'fact_checked'
  | 'visual_generated'
  | 'voice_generated'
  | 'video_rendered'
  | 'error';

export type JobStatus = 'queued' | 'processing' | 'completed' | 'failed';

export interface FactCheck {
  claim: string;
  source_section: string;
  confidence: number;
  source_chunk?: string;
}

export interface Scene {
  scene_id: number;
  title: string;
  script: string;
  visual_path?: string;
  voice_path?: string;
  video_path?: string;
  source_reference?: string;
  timestamps?: { start: number; end: number };
  status: SceneStatus;
  fact_checks: FactCheck[];
  visual_prompt?: string;
  duration: number;
  created_at: string;
  updated_at: string;
}

export interface SceneUpdate {
  scene_id: number;
  script?: string;
  visual_prompt?: string;
  regenerate_visual?: boolean;
  regenerate_voice?: boolean;
  tone?: ToneType;
}

export interface PipelineState {
  project_id: string;
  document_id?: string;
  scenes: Scene[];
  current_stage: string;
  completed_stages: string[];
  errors: string[];
  created_at: string;
  updated_at: string;
}

export interface Job {
  job_id: string;
  job_type: string;
  status: JobStatus;
  progress: number;
  result?: any;
  error?: string;
  created_at: string;
  updated_at: string;
}

export interface EditResult {
  status: string;
  project_id: string;
  scene_id: number;
  changes: string[];
  regeneration: {
    script: boolean;
    visual: boolean;
    voice: boolean;
    video: boolean;
  };
  jobs_queued: { type: string; job_id: string }[];
  reasoning: string[];
}

export interface ExportRequest {
  project_id: string;
  scene_ids?: number[];
  format: 'mp4' | 'webm';
  quality: 'low' | 'medium' | 'high';
  include_subtitles: boolean;
}

export interface ExportResponse {
  export_id: string;
  project_id: string;
  status: string;
  download_url?: string;
  progress: number;
}
