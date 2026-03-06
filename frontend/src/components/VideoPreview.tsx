/**
 * VideoPreview Component
 * 
 * Displays video preview with scene navigation.
 * Shows current scene and allows playback control.
 */

import React, { useState, useRef, useEffect } from 'react';
import {
  Play,
  Pause,
  SkipBack,
  SkipForward,
  Volume2,
  VolumeX,
  Maximize,
  Film,
  Download
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { cn } from '@/lib/utils';
import { Scene } from '@/types';

interface VideoPreviewProps {
  scenes: Scene[];
  currentSceneId?: number;
  onSceneChange?: (sceneId: number) => void;
  finalVideoUrl?: string;
  isExporting?: boolean;
  exportProgress?: number;
  onExport?: () => void;
}

export const VideoPreview: React.FC<VideoPreviewProps> = ({
  scenes,
  currentSceneId,
  onSceneChange,
  finalVideoUrl,
  isExporting = false,
  exportProgress = 0,
  onExport,
}) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolume] = useState(1);
  const [isMuted, setIsMuted] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);

  const currentScene = scenes.find((s) => s.scene_id === currentSceneId);
  const currentSceneIndex = scenes.findIndex((s) => s.scene_id === currentSceneId);

  // Get video source
  const videoSource = finalVideoUrl || currentScene?.video_path;

  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;

    const handleTimeUpdate = () => setCurrentTime(video.currentTime);
    const handleLoadedMetadata = () => setDuration(video.duration);
    const handleEnded = () => setIsPlaying(false);

    video.addEventListener('timeupdate', handleTimeUpdate);
    video.addEventListener('loadedmetadata', handleLoadedMetadata);
    video.addEventListener('ended', handleEnded);

    return () => {
      video.removeEventListener('timeupdate', handleTimeUpdate);
      video.removeEventListener('loadedmetadata', handleLoadedMetadata);
      video.removeEventListener('ended', handleEnded);
    };
  }, [videoSource]);

  const togglePlay = () => {
    const video = videoRef.current;
    if (!video) return;

    if (isPlaying) {
      video.pause();
    } else {
      video.play();
    }
    setIsPlaying(!isPlaying);
  };

  const handleSeek = (value: number[]) => {
    const video = videoRef.current;
    if (!video) return;

    video.currentTime = value[0];
    setCurrentTime(value[0]);
  };

  const handleVolumeChange = (value: number[]) => {
    const video = videoRef.current;
    if (!video) return;

    const newVolume = value[0];
    video.volume = newVolume;
    setVolume(newVolume);
    setIsMuted(newVolume === 0);
  };

  const toggleMute = () => {
    const video = videoRef.current;
    if (!video) return;

    if (isMuted) {
      video.volume = volume || 1;
      setIsMuted(false);
    } else {
      video.volume = 0;
      setIsMuted(true);
    }
  };

  const toggleFullscreen = () => {
    const container = document.getElementById('video-container');
    if (!container) return;

    if (!isFullscreen) {
      container.requestFullscreen?.();
    } else {
      document.exitFullscreen?.();
    }
    setIsFullscreen(!isFullscreen);
  };

  const goToPreviousScene = () => {
    if (currentSceneIndex > 0 && onSceneChange) {
      onSceneChange(scenes[currentSceneIndex - 1].scene_id);
    }
  };

  const goToNextScene = () => {
    if (currentSceneIndex < scenes.length - 1 && onSceneChange) {
      onSceneChange(scenes[currentSceneIndex + 1].scene_id);
    }
  };

  const formatTime = (time: number) => {
    const minutes = Math.floor(time / 60);
    const seconds = Math.floor(time % 60);
    return `${minutes}:${seconds.toString().padStart(2, '0')}`;
  };

  // If no video source, show placeholder
  if (!videoSource) {
    return (
      <div className="flex flex-col items-center justify-center h-full bg-gray-900 rounded-lg p-8">
        <Film className="w-16 h-16 text-gray-600 mb-4" />
        <p className="text-gray-400 text-lg mb-2">No video preview available</p>
        <p className="text-gray-500 text-sm mb-6">
          {scenes.some((s) => s.status === 'video_rendered')
            ? 'Select a scene with rendered video'
            : 'Generate and render scenes to see preview'}
        </p>
        
        {onExport && scenes.some((s) => s.status === 'voice_generated') && (
          <div className="text-center">
            <Button
              onClick={onExport}
              disabled={isExporting}
              className="mb-4"
            >
              {isExporting ? (
                <>
                  <div className="w-4 h-4 mr-2 animate-spin border-2 border-white border-t-transparent rounded-full" />
                  Exporting...
                </>
              ) : (
                <>
                  <Download className="w-4 h-4 mr-2" />
                  Export Final Video
                </>
              )}
            </Button>
            
            {isExporting && (
              <div className="w-64">
                <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-primary transition-all"
                    style={{ width: `${exportProgress}%` }}
                  />
                </div>
                <p className="text-sm text-gray-400 mt-2">{exportProgress}% complete</p>
              </div>
            )}
          </div>
        )}
      </div>
    );
  }

  return (
    <div
      id="video-container"
      className="relative flex flex-col bg-black rounded-lg overflow-hidden"
    >
      {/* Video Element */}
      <div className="relative flex-1 bg-gray-900">
        <video
          ref={videoRef}
          src={videoSource}
          className="w-full h-full object-contain"
          onClick={togglePlay}
        />
        
        {/* Scene Info Overlay */}
        {currentScene && !finalVideoUrl && (
          <div className="absolute top-4 left-4 bg-black/70 text-white px-3 py-2 rounded">
            <p className="font-medium">{currentScene.title}</p>
            <p className="text-sm text-gray-300">
              Scene {currentSceneIndex + 1} of {scenes.length}
            </p>
          </div>
        )}
      </div>

      {/* Controls */}
      <div className="bg-gray-900 p-4">
        {/* Progress Bar */}
        <div className="mb-4">
          <Slider
            value={[currentTime]}
            max={duration || 100}
            step={0.1}
            onValueChange={handleSeek}
            className="cursor-pointer"
          />
          <div className="flex justify-between text-xs text-gray-400 mt-1">
            <span>{formatTime(currentTime)}</span>
            <span>{formatTime(duration)}</span>
          </div>
        </div>

        {/* Control Buttons */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {/* Previous Scene */}
            {!finalVideoUrl && (
              <Button
                variant="ghost"
                size="icon"
                onClick={goToPreviousScene}
                disabled={currentSceneIndex <= 0}
                className="text-white hover:bg-white/20"
              >
                <SkipBack className="w-5 h-5" />
              </Button>
            )}

            {/* Play/Pause */}
            <Button
              variant="ghost"
              size="icon"
              onClick={togglePlay}
              className="text-white hover:bg-white/20"
            >
              {isPlaying ? (
                <Pause className="w-5 h-5" />
              ) : (
                <Play className="w-5 h-5" />
              )}
            </Button>

            {/* Next Scene */}
            {!finalVideoUrl && (
              <Button
                variant="ghost"
                size="icon"
                onClick={goToNextScene}
                disabled={currentSceneIndex >= scenes.length - 1}
                className="text-white hover:bg-white/20"
              >
                <SkipForward className="w-5 h-5" />
              </Button>
            )}

            {/* Volume */}
            <div className="flex items-center gap-2 ml-4">
              <Button
                variant="ghost"
                size="icon"
                onClick={toggleMute}
                className="text-white hover:bg-white/20"
              >
                {isMuted ? (
                  <VolumeX className="w-5 h-5" />
                ) : (
                  <Volume2 className="w-5 h-5" />
                )}
              </Button>
              <Slider
                value={[isMuted ? 0 : volume]}
                max={1}
                step={0.1}
                onValueChange={handleVolumeChange}
                className="w-24"
              />
            </div>
          </div>

          {/* Right Controls */}
          <div className="flex items-center gap-2">
            {onExport && (
              <Button
                variant="ghost"
                size="sm"
                onClick={onExport}
                disabled={isExporting}
                className="text-white hover:bg-white/20"
              >
                <Download className="w-4 h-4 mr-2" />
                Export
              </Button>
            )}

            <Button
              variant="ghost"
              size="icon"
              onClick={toggleFullscreen}
              className="text-white hover:bg-white/20"
            >
              <Maximize className="w-5 h-5" />
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default VideoPreview;
