/**
 * Custom hook for managing scenes state and operations.
 * Provides methods for loading, updating, and regenerating scenes.
 */

import { useState, useCallback, useEffect } from 'react';
import { getScenes, editScene, regenerateScene, getScene } from '@/services/api';
import { Scene, SceneUpdate, EditResult } from '@/types';

interface UseScenesOptions {
  projectId: string;
  autoLoad?: boolean;
}

interface UseScenesReturn {
  scenes: Scene[];
  isLoading: boolean;
  error: string | null;
  loadScenes: () => Promise<void>;
  updateScene: (update: SceneUpdate) => Promise<EditResult | null>;
  regenerateSceneComponent: (
    sceneId: number,
    component: 'script' | 'visual' | 'voice' | 'video'
  ) => Promise<any>;
  getSceneById: (sceneId: number) => Scene | undefined;
  refreshScene: (sceneId: number) => Promise<void>;
}

export const useScenes = (options: UseScenesOptions): UseScenesReturn => {
  const { projectId, autoLoad = true } = options;

  const [scenes, setScenes] = useState<Scene[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadScenes = useCallback(async () => {
    if (!projectId) return;

    setIsLoading(true);
    setError(null);

    try {
      const response = await getScenes(projectId);
      setScenes(response.scenes);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load scenes');
      console.error('Error loading scenes:', err);
    } finally {
      setIsLoading(false);
    }
  }, [projectId]);

  const updateScene = useCallback(async (update: SceneUpdate): Promise<EditResult | null> => {
    if (!projectId) return null;

    try {
      const result = await editScene(projectId, update);
      
      // Update local state with the changes
      setScenes((prev) =>
        prev.map((scene) =>
          scene.scene_id === update.scene_id
            ? { ...scene, ...update, updated_at: new Date().toISOString() }
            : scene
        )
      );

      return result;
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to update scene');
      console.error('Error updating scene:', err);
      return null;
    }
  }, [projectId]);

  const regenerateSceneComponent = useCallback(
    async (
      sceneId: number,
      component: 'script' | 'visual' | 'voice' | 'video'
    ): Promise<any> => {
      if (!projectId) return null;

      try {
        const options = {
          regenerate_script: component === 'script',
          regenerate_visual: component === 'visual',
          regenerate_voice: component === 'voice',
          regenerate_video: component === 'video',
        };

        const result = await regenerateScene(projectId, sceneId, options);
        return result;
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to regenerate scene');
        console.error('Error regenerating scene:', err);
        return null;
      }
    },
    [projectId]
  );

  const getSceneById = useCallback(
    (sceneId: number): Scene | undefined => {
      return scenes.find((s) => s.scene_id === sceneId);
    },
    [scenes]
  );

  const refreshScene = useCallback(
    async (sceneId: number): Promise<void> => {
      if (!projectId) return;

      try {
        const scene = await getScene(projectId, sceneId);
        setScenes((prev) =>
          prev.map((s) => (s.scene_id === sceneId ? scene : s))
        );
      } catch (err) {
        console.error('Error refreshing scene:', err);
      }
    },
    [projectId]
  );

  // Auto-load scenes on mount
  useEffect(() => {
    if (autoLoad && projectId) {
      loadScenes();
    }
  }, [autoLoad, projectId, loadScenes]);

  return {
    scenes,
    isLoading,
    error,
    loadScenes,
    updateScene,
    regenerateSceneComponent,
    getSceneById,
    refreshScene,
  };
};

export default useScenes;
