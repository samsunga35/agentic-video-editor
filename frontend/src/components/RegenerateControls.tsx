/**
 * RegenerateControls Component
 * 
 * Shows active regeneration jobs and their progress.
 * Allows users to track background task completion.
 */

import React from 'react';
import { 
  RefreshCw, 
  Image as ImageIcon, 
  Mic, 
  Film, 
  FileText,
  CheckCircle2,
  AlertCircle,
  X
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { cn } from '@/lib/utils';

interface Job {
  job_id: string;
  job_type: string;
  status: 'queued' | 'processing' | 'completed' | 'failed';
  progress: number;
  scene_id?: number;
  error?: string;
}

interface RegenerateControlsProps {
  jobs: Job[];
  onDismiss?: (jobId: string) => void;
  onRetry?: (jobId: string) => void;
}

const getJobIcon = (jobType: string) => {
  switch (jobType) {
    case 'generate_visual':
      return ImageIcon;
    case 'generate_voice':
      return Mic;
    case 'render_scene_video':
    case 'export_final_video':
      return Film;
    default:
      return RefreshCw;
  }
};

const getJobLabel = (jobType: string) => {
  switch (jobType) {
    case 'generate_visual':
      return 'Generating Visual';
    case 'generate_voice':
      return 'Generating Voice';
    case 'render_scene_video':
      return 'Rendering Scene Video';
    case 'export_final_video':
      return 'Exporting Final Video';
    default:
      return 'Processing';
  }
};

const getStatusColor = (status: string) => {
  switch (status) {
    case 'completed':
      return 'text-green-500';
    case 'failed':
      return 'text-red-500';
    case 'processing':
      return 'text-blue-500';
    default:
      return 'text-gray-500';
  }
};

const getStatusBg = (status: string) => {
  switch (status) {
    case 'completed':
      return 'bg-green-50 border-green-200';
    case 'failed':
      return 'bg-red-50 border-red-200';
    case 'processing':
      return 'bg-blue-50 border-blue-200';
    default:
      return 'bg-gray-50 border-gray-200';
  }
};

export const RegenerateControls: React.FC<RegenerateControlsProps> = ({
  jobs,
  onDismiss,
  onRetry,
}) => {
  if (jobs.length === 0) {
    return null;
  }

  // Sort jobs: processing first, then queued, then completed/failed
  const sortedJobs = [...jobs].sort((a, b) => {
    const order = { processing: 0, queued: 1, completed: 2, failed: 3 };
    return order[a.status] - order[b.status];
  });

  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider">
        Background Jobs ({jobs.length})
      </h3>

      <div className="space-y-2 max-h-64 overflow-y-auto">
        {sortedJobs.map((job) => {
          const Icon = getJobIcon(job.job_type);
          const isActive = job.status === 'processing' || job.status === 'queued';

          return (
            <div
              key={job.job_id}
              className={cn(
                'p-3 rounded-lg border transition-all',
                getStatusBg(job.status)
              )}
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className={cn('p-2 rounded-full bg-white', getStatusColor(job.status))}>
                    {job.status === 'processing' ? (
                      <RefreshCw className="w-4 h-4 animate-spin" />
                    ) : job.status === 'completed' ? (
                      <CheckCircle2 className="w-4 h-4" />
                    ) : job.status === 'failed' ? (
                      <AlertCircle className="w-4 h-4" />
                    ) : (
                      <Icon className="w-4 h-4" />
                    )}
                  </div>

                  <div>
                    <p className="font-medium text-sm">
                      {getJobLabel(job.job_type)}
                      {job.scene_id && (
                        <span className="text-gray-500 ml-1">
                          (Scene {job.scene_id})
                        </span>
                      )}
                    </p>
                    <p className={cn('text-xs capitalize', getStatusColor(job.status))}>
                      {job.status}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-1">
                  {job.status === 'failed' && onRetry && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => onRetry(job.job_id)}
                      className="h-7 text-xs"
                    >
                      Retry
                    </Button>
                  )}

                  {(job.status === 'completed' || job.status === 'failed') && onDismiss && (
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => onDismiss(job.job_id)}
                      className="h-7 w-7"
                    >
                      <X className="w-4 h-4" />
                    </Button>
                  )}
                </div>
              </div>

              {/* Progress Bar */}
              {isActive && (
                <div className="mt-3">
                  <Progress value={job.progress} className="h-1.5" />
                  <p className="text-xs text-gray-500 mt-1 text-right">
                    {job.progress}%
                  </p>
                </div>
              )}

              {/* Error Message */}
              {job.status === 'failed' && job.error && (
                <p className="mt-2 text-xs text-red-600">
                  {job.error}
                </p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default RegenerateControls;
