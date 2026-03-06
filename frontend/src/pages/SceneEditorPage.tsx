/**
 * SceneEditorPage
 * 
 * Main editing interface with three-panel layout:
 * - Left: Scene list
 * - Center: Video preview
 * - Right: Scene editor
 */

import React, { useState, useEffect, useCallback } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { ArrowLeft, Download, Loader2, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { SceneList } from '@/components/SceneList';
import { SceneEditor } from '@/components/SceneEditor';
import { VideoPreview } from '@/components/VideoPreview';
import { RegenerateControls } from '@/components/RegenerateControls';
import { useScenes } from '@/hooks/useScenes';
import { useJobPolling } from '@/hooks/useJobPolling';
import { exportVideo, getProjectJobs } from '@/services/api';
import { Scene, SceneUpdate, Job } from '@/types';

interface LocationState {
  projectId: string;
  documentId: string;
  tone: string;
}

export const SceneEditorPage: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { projectId, documentId, tone } = (location.state as LocationState) || {};

  const [selectedSceneId, setSelectedSceneId] = useState<number | undefined>();
  const [activeJobs, setActiveJobs] = useState<Job[]>([]);
  const [isExporting, setIsExporting] = useState(false);
  const [exportProgress, setExportProgress] = useState(0);
  const [exportJobId, setExportJobId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Load scenes
  const {
    scenes,
    isLoading: scenesLoading,
    updateScene,
    regenerateSceneComponent,
    refreshScene,
  } = useScenes({ projectId, autoLoad: true });

  // Select first scene when loaded
  useEffect(() => {
    if (scenes.length > 0 && !selectedSceneId) {
      setSelectedSceneId(scenes[0].scene_id);
    }
  }, [scenes, selectedSceneId]);

  // Poll for active jobs
  const pollActiveJobs = useCallback(async () => {
    if (!projectId) return;

    try {
      const response = await getProjectJobs(projectId);
      const jobs = response.jobs.filter(
        (job) => job.status === 'queued' || job.status === 'processing'
      );
      setActiveJobs(jobs);

      // Refresh scenes when jobs complete
      jobs.forEach((job) => {
        if (job.status === 'completed' && job.result) {
          const sceneId = job.result?.scene_id || job.payload?.scene_id;
          if (sceneId) {
            refreshScene(sceneId);
          }
        }
      });
    } catch (err) {
      console.error('Error polling jobs:', err);
    }
  }, [projectId, refreshScene]);

  // Set up job polling interval
  useEffect(() => {
    if (!projectId) return;

    pollActiveJobs();
    const interval = setInterval(pollActiveJobs, 2000);

    return () => clearInterval(interval);
  }, [projectId, pollActiveJobs]);

  // Export job polling
  const { job: exportJob } = useJobPolling({
    enabled: !!exportJobId,
    onComplete: () => {
      setIsExporting(false);
      setExportProgress(100);
    },
    onFailed: () => {
      setIsExporting(false);
      setError('Video export failed');
    },
  });

  // Handle scene update
  const handleUpdateScene = async (update: SceneUpdate) => {
    setError(null);

    try {
      const result = await updateScene(update);

      if (result?.jobs_queued) {
        // Add new jobs to active jobs
        result.jobs_queued.forEach((job) => {
          setActiveJobs((prev) => [
            ...prev,
            {
              job_id: job.job_id,
              job_type: job.type === 'visual' ? 'generate_visual' : 
                        job.type === 'voice' ? 'generate_voice' : 'render_scene_video',
              status: 'queued',
              progress: 0,
              scene_id: update.scene_id,
            },
          ]);
        });
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to update scene');
    }
  };

  // Handle component regeneration
  const handleRegenerate = async (
    sceneId: number,
    component: 'visual' | 'voice' | 'video'
  ) => {
    setError(null);

    try {
      const result = await regenerateSceneComponent(sceneId, component);

      if (result?.regeneration_results) {
        result.regeneration_results.forEach((item: any) => {
          if (item.job_id) {
            setActiveJobs((prev) => [
              ...prev,
              {
                job_id: item.job_id,
                job_type: component === 'visual' ? 'generate_visual' : 
                          component === 'voice' ? 'generate_voice' : 'render_scene_video',
                status: 'queued',
                progress: 0,
                scene_id: sceneId,
              },
            ]);
          }
        });
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to regenerate');
    }
  };

  // Handle video export
  const handleExport = async () => {
    setIsExporting(true);
    setExportProgress(0);
    setError(null);

    try {
      const result = await exportVideo({
        project_id: projectId,
        format: 'mp4',
        quality: 'high',
        include_subtitles: true,
      });

      setExportJobId(result.export_id);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to start export');
      setIsExporting(false);
    }
  };

  // Handle job dismissal
  const handleDismissJob = (jobId: string) => {
    setActiveJobs((prev) => prev.filter((job) => job.job_id !== jobId));
  };

  // Get selected scene
  const selectedScene = scenes.find((s) => s.scene_id === selectedSceneId);

  // Redirect if no project
  if (!projectId) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Alert className="max-w-md">
          <AlertCircle className="w-4 h-4" />
          <AlertDescription>
            No project found. Please upload a document first.
          </AlertDescription>
          <Button onClick={() => navigate('/')} className="mt-4">
            Go to Upload
          </Button>
        </Alert>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Header */}
      <header className="bg-white border-b px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate('/')}
            >
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back
            </Button>
            <div>
              <h1 className="text-xl font-semibold">Scene Editor</h1>
              <p className="text-sm text-gray-500">Project: {projectId.slice(0, 8)}...</p>
            </div>
          </div>

          <Button
            onClick={handleExport}
            disabled={isExporting || scenes.length === 0}
          >
            {isExporting ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Exporting...
              </>
            ) : (
              <>
                <Download className="w-4 h-4 mr-2" />
                Export Video
              </>
            )}
          </Button>
        </div>
      </header>

      {/* Error Alert */}
      {error && (
        <div className="px-6 py-2">
          <Alert variant="destructive">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        </div>
      )}

      {/* Main Content */}
      <div className="flex h-[calc(100vh-80px)]">
        {/* Left Panel - Scene List */}
        <div className="w-80 bg-white border-r overflow-y-auto">
          <SceneList
            scenes={scenes}
            selectedSceneId={selectedSceneId}
            onSelectScene={setSelectedSceneId}
            isLoading={scenesLoading}
          />
        </div>

        {/* Center Panel - Video Preview */}
        <div className="flex-1 p-6 flex flex-col">
          <VideoPreview
            scenes={scenes}
            currentSceneId={selectedSceneId}
            onSceneChange={setSelectedSceneId}
            isExporting={isExporting}
            exportProgress={exportProgress}
            onExport={handleExport}
          />
        </div>

        {/* Right Panel - Scene Editor */}
        <div className="w-96 bg-white border-l overflow-y-auto p-6">
          <div className="space-y-6">
            {selectedScene ? (
              <SceneEditor
                scene={selectedScene}
                onUpdate={handleUpdateScene}
                onRegenerate={(component) =>
                  handleRegenerate(selectedScene.scene_id, component)
                }
                isUpdating={scenesLoading}
                activeJobs={activeJobs
                  .filter((job) => job.scene_id === selectedScene.scene_id)
                  .map((job) => ({
                    type: job.job_type,
                    progress: job.progress,
                  }))}
              />
            ) : (
              <div className="text-center py-12">
                <p className="text-gray-500">Select a scene to edit</p>
              </div>
            )}

            {/* Regenerate Controls */}
            <RegenerateControls
              jobs={activeJobs}
              onDismiss={handleDismissJob}
            />
          </div>
        </div>
      </div>
    </div>
  );
};

export default SceneEditorPage;
