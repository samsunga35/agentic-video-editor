/**
 * SceneEditor Component
 * 
 * Provides inline editing for scene script, visual, and voice.
 * Triggers regeneration based on edit rules.
 */

import React, { useState, useEffect } from 'react';
import { 
  Save, 
  RefreshCw, 
  Image as ImageIcon, 
  Mic, 
  FileText,
  Wand2,
  AlertCircle,
  CheckCircle2
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Progress } from '@/components/ui/progress';
import { cn } from '@/lib/utils';
import { Scene, SceneUpdate, ToneType } from '@/types';

interface SceneEditorProps {
  scene: Scene;
  onUpdate: (update: SceneUpdate) => Promise<void>;
  onRegenerate: (component: 'visual' | 'voice' | 'video') => Promise<void>;
  isUpdating?: boolean;
  activeJobs?: { type: string; progress: number }[];
}

const TONE_OPTIONS: { value: ToneType; label: string }[] = [
  { value: 'conversational', label: 'Conversational' },
  { value: 'technical', label: 'Technical' },
  { value: 'beginner', label: 'Beginner-friendly' },
  { value: 'formal', label: 'Formal' },
  { value: 'humorous', label: 'Humorous' },
];

export const SceneEditor: React.FC<SceneEditorProps> = ({
  scene,
  onUpdate,
  onRegenerate,
  isUpdating = false,
  activeJobs = [],
}) => {
  const [script, setScript] = useState(scene.script);
  const [visualPrompt, setVisualPrompt] = useState(scene.visual_prompt || '');
  const [tone, setTone] = useState<ToneType>('conversational');
  const [hasChanges, setHasChanges] = useState(false);
  const [showRegenWarning, setShowRegenWarning] = useState(false);

  // Reset form when scene changes
  useEffect(() => {
    setScript(scene.script);
    setVisualPrompt(scene.visual_prompt || '');
    setHasChanges(false);
    setShowRegenWarning(false);
  }, [scene.scene_id]);

  const handleScriptChange = (value: string) => {
    setScript(value);
    setHasChanges(value !== scene.script);
    if (value !== scene.script) {
      setShowRegenWarning(true);
    }
  };

  const handleVisualPromptChange = (value: string) => {
    setVisualPrompt(value);
    setHasChanges(value !== (scene.visual_prompt || ''));
  };

  const handleSave = async () => {
    const update: SceneUpdate = {
      scene_id: scene.scene_id,
      script: script !== scene.script ? script : undefined,
      visual_prompt: visualPrompt !== (scene.visual_prompt || '') ? visualPrompt : undefined,
      tone,
    };

    await onUpdate(update);
    setHasChanges(false);
    setShowRegenWarning(false);
  };

  const getActiveJobForType = (type: string) => {
    return activeJobs.find((job) => job.type === type);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold">{scene.title}</h2>
          <p className="text-sm text-gray-500">Scene {scene.scene_id}</p>
        </div>
        
        {hasChanges && (
          <Button onClick={handleSave} disabled={isUpdating} size="sm">
            {isUpdating ? (
              <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
            ) : (
              <Save className="w-4 h-4 mr-2" />
            )}
            Save Changes
          </Button>
        )}
      </div>

      {/* Regeneration Warning */}
      {showRegenWarning && (
        <Alert className="bg-yellow-50 border-yellow-200">
          <AlertCircle className="w-4 h-4 text-yellow-600" />
          <AlertDescription className="text-yellow-700">
            Script changes will regenerate visuals, voice, and video for this scene.
          </AlertDescription>
        </Alert>
      )}

      <Tabs defaultValue="script" className="w-full">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="script">
            <FileText className="w-4 h-4 mr-2" />
            Script
          </TabsTrigger>
          <TabsTrigger value="visual">
            <ImageIcon className="w-4 h-4 mr-2" />
            Visual
          </TabsTrigger>
          <TabsTrigger value="voice">
            <Mic className="w-4 h-4 mr-2" />
            Voice
          </TabsTrigger>
        </TabsList>

        {/* Script Tab */}
        <TabsContent value="script" className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="tone">Tone</Label>
            <select
              id="tone"
              value={tone}
              onChange={(e) => setTone(e.target.value as ToneType)}
              className="w-full p-2 border rounded-md"
            >
              {TONE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="script">Narration Script</Label>
            <Textarea
              id="script"
              value={script}
              onChange={(e) => handleScriptChange(e.target.value)}
              placeholder="Enter narration script..."
              className="min-h-[200px] font-mono text-sm"
            />
            <p className="text-xs text-gray-500">
              {script.split(/\s+/).filter(Boolean).length} words • 
              Estimated: {Math.round((script.split(/\s+/).filter(Boolean).length / 130) * 60)}s
            </p>
          </div>

          {/* Fact Checks */}
          {scene.fact_checks && scene.fact_checks.length > 0 && (
            <div className="space-y-2">
              <Label>Fact Checks</Label>
              <div className="space-y-2">
                {scene.fact_checks.map((check, i) => (
                  <div key={i} className="p-3 bg-green-50 rounded-lg border border-green-200">
                    <div className="flex items-start gap-2">
                      <CheckCircle2 className="w-4 h-4 text-green-500 mt-0.5" />
                      <div>
                        <p className="text-sm font-medium text-green-800">{check.claim}</p>
                        <p className="text-xs text-green-600 mt-1">
                          Source: {check.source_section} • Confidence: {Math.round(check.confidence * 100)}%
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </TabsContent>

        {/* Visual Tab */}
        <TabsContent value="visual" className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="visual-prompt">Image Generation Prompt</Label>
            <Textarea
              id="visual-prompt"
              value={visualPrompt}
              onChange={(e) => handleVisualPromptChange(e.target.value)}
              placeholder="Describe the visual for this scene..."
              className="min-h-[100px]"
            />
          </div>

          {/* Current Visual */}
          {scene.visual_path ? (
            <div className="space-y-2">
              <Label>Current Visual</Label>
              <div className="relative aspect-video bg-gray-100 rounded-lg overflow-hidden">
                <img
                  src={`/storage/images/${scene.visual_path}`}
                  alt={`Scene ${scene.scene_id} visual`}
                  className="w-full h-full object-cover"
                />
              </div>
            </div>
          ) : (
            <div className="aspect-video bg-gray-100 rounded-lg flex items-center justify-center">
              <p className="text-gray-400">No visual generated yet</p>
            </div>
          )}

          {/* Regenerate Button */}
          <Button
            variant="outline"
            onClick={() => onRegenerate('visual')}
            disabled={!!getActiveJobForType('visual')}
            className="w-full"
          >
            <Wand2 className="w-4 h-4 mr-2" />
            Regenerate Visual
          </Button>

          {/* Progress */}
          {getActiveJobForType('visual') && (
            <div className="space-y-2">
              <Progress value={getActiveJobForType('visual')?.progress || 0} />
              <p className="text-sm text-gray-500 text-center">
                Generating visual... {getActiveJobForType('visual')?.progress}%
              </p>
            </div>
          )}
        </TabsContent>

        {/* Voice Tab */}
        <TabsContent value="voice" className="space-y-4">
          {/* Current Voice */}
          {scene.voice_path ? (
            <div className="space-y-2">
              <Label>Voice Preview</Label>
              <audio
                controls
                className="w-full"
                src={`/storage/audio/${scene.voice_path}`}
              >
                Your browser does not support the audio element.
              </audio>
            </div>
          ) : (
            <div className="p-8 bg-gray-100 rounded-lg text-center">
              <Mic className="w-12 h-12 mx-auto text-gray-300 mb-2" />
              <p className="text-gray-400">No voice generated yet</p>
            </div>
          )}

          {/* Regenerate Button */}
          <Button
            variant="outline"
            onClick={() => onRegenerate('voice')}
            disabled={!!getActiveJobForType('voice')}
            className="w-full"
          >
            <RefreshCw className="w-4 h-4 mr-2" />
            Regenerate Voice
          </Button>

          {/* Progress */}
          {getActiveJobForType('voice') && (
            <div className="space-y-2">
              <Progress value={getActiveJobForType('voice')?.progress || 0} />
              <p className="text-sm text-gray-500 text-center">
                Generating voice... {getActiveJobForType('voice')?.progress}%
              </p>
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default SceneEditor;
