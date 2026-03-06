/**
 * API service for communicating with the backend.
 * Provides methods for all REST API endpoints.
 */

import axios, { AxiosInstance, AxiosProgressEvent } from 'axios';
import { Scene, SceneUpdate, Job, EditResult, ExportRequest, ExportResponse } from '@/types';

// API base URL
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

// Create axios instance
const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 60000, // 60 second timeout
});

// Request/Response interceptors for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

/**
 * Upload a document to the backend
 */
export const uploadDocument = async (
  file: File,
  onProgress?: (progress: number) => void
): Promise<{ document_id: string; filename: string; message: string }> => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await apiClient.post('/upload-document', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (progressEvent: AxiosProgressEvent) => {
      if (onProgress && progressEvent.total) {
        const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onProgress(progress);
      }
    },
  });

  return response.data;
};

/**
 * Generate scenes from uploaded document
 */
export const generateScenes = async (
  documentId: string,
  tone: string = 'conversational'
): Promise<{ project_id: string; status: string; message: string }> => {
  const response = await apiClient.post('/generate-scenes', null, {
    params: { document_id: documentId, tone },
  });
  return response.data;
};

/**
 * Run the full pipeline
 */
export const runPipeline = async (
  projectId: string,
  documentContent: string,
  tone: string = 'conversational'
): Promise<any> => {
  const response = await apiClient.post('/run-pipeline', null, {
    params: { project_id: projectId, document_content: documentContent, tone },
  });
  return response.data;
};

/**
 * Generate script for a scene
 */
export const generateScript = async (params: {
  project_id: string;
  scene_id: number;
  scene_title: string;
  scene_description: string;
  tone?: string;
  document_context?: string;
}): Promise<{ script: string; word_count: number; estimated_duration: number }> => {
  const response = await apiClient.post('/generate-script', null, { params });
  return response.data;
};

/**
 * Queue visual generation for a scene
 */
export const generateVisuals = async (params: {
  project_id: string;
  scene_id: number;
  script: string;
  scene_title: string;
}): Promise<{ status: string; job_id: string; message: string }> => {
  const response = await apiClient.post('/generate-visuals', null, { params });
  return response.data;
};

/**
 * Queue voice generation for a scene
 */
export const generateVoice = async (params: {
  project_id: string;
  scene_id: number;
  script: string;
}): Promise<{ status: string; job_id: string; message: string }> => {
  const response = await apiClient.post('/generate-voice', null, { params });
  return response.data;
};

/**
 * Get all scenes for a project
 */
export const getScenes = async (projectId: string): Promise<{ project_id: string; scene_count: number; scenes: Scene[] }> => {
  const response = await apiClient.get('/scenes', { params: { project_id: projectId } });
  return response.data;
};

/**
 * Get a specific scene
 */
export const getScene = async (projectId: string, sceneId: number): Promise<Scene> => {
  const response = await apiClient.get(`/scenes/${sceneId}`, { params: { project_id: projectId } });
  return response.data;
};

/**
 * Edit a scene with intelligent regeneration
 */
export const editScene = async (
  projectId: string,
  update: SceneUpdate
): Promise<EditResult> => {
  const response = await apiClient.post('/edit-scene', update, {
    params: { project_id: projectId },
  });
  return response.data;
};

/**
 * Regenerate specific components of a scene
 */
export const regenerateScene = async (
  projectId: string,
  sceneId: number,
  options: {
    regenerate_script?: boolean;
    regenerate_visual?: boolean;
    regenerate_voice?: boolean;
    regenerate_video?: boolean;
    reason?: string;
  }
): Promise<any> => {
  const response = await apiClient.post('/regenerate-scene', {
    scene_id: sceneId,
    ...options,
  }, {
    params: { project_id: projectId },
  });
  return response.data;
};

/**
 * Get job status
 */
export const getJobStatus = async (jobId: string): Promise<Job> => {
  const response = await apiClient.get(`/job-status/${jobId}`);
  return response.data;
};

/**
 * Get all jobs for a project
 */
export const getProjectJobs = async (projectId: string): Promise<{ project_id: string; jobs: Job[] }> => {
  const response = await apiClient.get(`/project-jobs/${projectId}`);
  return response.data;
};

/**
 * Export final video
 */
export const exportVideo = async (request: ExportRequest): Promise<ExportResponse> => {
  const response = await apiClient.post('/export-video', request);
  return response.data;
};

/**
 * Download exported video
 */
export const downloadVideo = (projectId: string): string => {
  return `${API_BASE_URL}/download-video/${projectId}`;
};

/**
 * Health check
 */
export const healthCheck = async (): Promise<{ status: string; service: string; version: string }> => {
  const response = await apiClient.get('/health');
  return response.data;
};

export default apiClient;
