/**
 * SceneList Component
 * 
 * Displays a list of scenes with status indicators.
 * Allows selecting scenes for editing.
 */

import React from 'react';
import { 
  Film, 
  Mic, 
  Image as ImageIcon, 
  FileText, 
  CheckCircle2, 
  Clock,
  AlertCircle,
  Play
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Scene, SceneStatus } from '@/types';

interface SceneListProps {
  scenes: Scene[];
  selectedSceneId?: number;
  onSelectScene: (sceneId: number) => void;
  isLoading?: boolean;
}

const getStatusIcon = (status: SceneStatus) => {
  switch (status) {
    case 'video_rendered':
      return <CheckCircle2 className="w-4 h-4 text-green-500" />;
    case 'voice_generated':
      return <Mic className="w-4 h-4 text-blue-500" />;
    case 'visual_generated':
      return <ImageIcon className="w-4 h-4 text-purple-500" />;
    case 'script_generated':
    case 'fact_checked':
      return <FileText className="w-4 h-4 text-yellow-500" />;
    case 'error':
      return <AlertCircle className="w-4 h-4 text-red-500" />;
    default:
      return <Clock className="w-4 h-4 text-gray-400" />;
  }
};

const getStatusColor = (status: SceneStatus): string => {
  switch (status) {
    case 'video_rendered':
      return 'bg-green-50 border-green-200';
    case 'voice_generated':
      return 'bg-blue-50 border-blue-200';
    case 'visual_generated':
      return 'bg-purple-50 border-purple-200';
    case 'script_generated':
    case 'fact_checked':
      return 'bg-yellow-50 border-yellow-200';
    case 'error':
      return 'bg-red-50 border-red-200';
    default:
      return 'bg-gray-50 border-gray-200';
  }
};

const getComponentStatus = (scene: Scene) => {
  const components = [];
  
  if (scene.script) {
    components.push({ icon: FileText, label: 'Script', color: 'text-green-500' });
  }
  if (scene.visual_path) {
    components.push({ icon: ImageIcon, label: 'Visual', color: 'text-green-500' });
  }
  if (scene.voice_path) {
    components.push({ icon: Mic, label: 'Voice', color: 'text-green-500' });
  }
  if (scene.video_path) {
    components.push({ icon: Film, label: 'Video', color: 'text-green-500' });
  }
  
  return components;
};

export const SceneList: React.FC<SceneListProps> = ({
  scenes,
  selectedSceneId,
  onSelectScene,
  isLoading = false,
}) => {
  if (isLoading) {
    return (
      <div className="p-4 space-y-3">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-20 bg-gray-100 animate-pulse rounded-lg" />
        ))}
      </div>
    );
  }

  if (scenes.length === 0) {
    return (
      <div className="p-8 text-center">
        <Film className="w-12 h-12 mx-auto text-gray-300 mb-3" />
        <p className="text-gray-500">No scenes yet</p>
        <p className="text-sm text-gray-400">Upload a document to generate scenes</p>
      </div>
    );
  }

  return (
    <div className="space-y-2 p-2">
      <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider px-2 mb-3">
        Scenes ({scenes.length})
      </h3>
      
      {scenes.map((scene, index) => {
        const isSelected = selectedSceneId === scene.scene_id;
        const componentStatus = getComponentStatus(scene);
        
        return (
          <button
            key={scene.scene_id}
            onClick={() => onSelectScene(scene.scene_id)}
            className={cn(
              'w-full text-left p-3 rounded-lg border transition-all',
              'hover:shadow-md hover:border-primary/30',
              isSelected && 'ring-2 ring-primary border-primary',
              getStatusColor(scene.status)
            )}
          >
            <div className="flex items-start gap-3">
              {/* Scene Number */}
              <div className="flex-shrink-0 w-8 h-8 bg-white rounded-full flex items-center justify-center text-sm font-medium border">
                {index + 1}
              </div>
              
              {/* Scene Info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-medium text-gray-900 truncate">
                    {scene.title}
                  </span>
                  {getStatusIcon(scene.status)}
                </div>
                
                {/* Component Status */}
                <div className="flex items-center gap-2 text-xs">
                  {componentStatus.length > 0 ? (
                    componentStatus.map((comp, i) => (
                      <span key={i} className={cn('flex items-center gap-1', comp.color)}>
                        <comp.icon className="w-3 h-3" />
                        {comp.label}
                      </span>
                    ))
                  ) : (
                    <span className="text-gray-400">Pending generation...</span>
                  )}
                </div>
                
                {/* Duration */}
                {scene.duration > 0 && (
                  <div className="mt-1 text-xs text-gray-500">
                    Duration: {Math.round(scene.duration)}s
                  </div>
                )}
              </div>
              
              {/* Play Indicator */}
              {scene.video_path && (
                <Play className="w-4 h-4 text-gray-400 flex-shrink-0" />
              )}
            </div>
          </button>
        );
      })}
    </div>
  );
};

export default SceneList;
