/**
 * UploadPage
 * 
 * First step of the video creation workflow.
 * Allows users to upload documents and configure generation settings.
 */

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileText, Settings, ArrowRight, CheckCircle2, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { DocumentUploader } from '@/components/DocumentUploader';
import { uploadDocument, generateScenes } from '@/services/api';
import { ToneType } from '@/types';

const TONE_OPTIONS: { value: ToneType; label: string; description: string }[] = [
  {
    value: 'conversational',
    label: 'Conversational',
    description: 'Friendly, engaging tone suitable for general audiences',
  },
  {
    value: 'technical',
    label: 'Technical',
    description: 'Precise language with industry terminology',
  },
  {
    value: 'beginner',
    label: 'Beginner-friendly',
    description: 'Simple explanations without jargon',
  },
  {
    value: 'formal',
    label: 'Formal',
    description: 'Professional, academic style',
  },
  {
    value: 'humorous',
    label: 'Humorous',
    description: 'Lighthearted and entertaining',
  },
];

export const UploadPage: React.FC = () => {
  const navigate = useNavigate();
  const [uploadedDocument, setUploadedDocument] = useState<{
    document_id: string;
    filename: string;
  } | null>(null);
  const [selectedTone, setSelectedTone] = useState<ToneType>('conversational');
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleUpload = async (file: File) => {
    setIsUploading(true);
    setUploadProgress(0);
    setError(null);

    try {
      const result = await uploadDocument(file, (progress) => {
        setUploadProgress(progress);
      });

      setUploadedDocument({
        document_id: result.document_id,
        filename: result.filename,
      });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to upload document');
    } finally {
      setIsUploading(false);
    }
  };

  const handleGenerateScenes = async () => {
    if (!uploadedDocument) return;

    setIsGenerating(true);
    setError(null);

    try {
      const result = await generateScenes(uploadedDocument.document_id, selectedTone);

      // Navigate to editor page with project info
      navigate('/editor', {
        state: {
          projectId: result.project_id,
          documentId: uploadedDocument.document_id,
          tone: selectedTone,
        },
      });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to generate scenes');
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 py-12 px-4">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="text-center mb-10">
          <h1 className="text-4xl font-bold text-gray-900 mb-4">
            Create AI-Powered Video
          </h1>
          <p className="text-lg text-gray-600">
            Upload a document and let AI transform it into an engaging video
          </p>
        </div>

        {/* Error Alert */}
        {error && (
          <Alert variant="destructive" className="mb-6">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        <div className="grid gap-6 md:grid-cols-2">
          {/* Upload Section */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="w-5 h-5" />
                1. Upload Document
              </CardTitle>
              <CardDescription>
                Upload your document (PDF, DOCX, or TXT)
              </CardDescription>
            </CardHeader>
            <CardContent>
              <DocumentUploader
                onUpload={handleUpload}
                isUploading={isUploading}
                uploadProgress={uploadProgress}
              />

              {uploadedDocument && (
                <Alert className="mt-4 bg-green-50 border-green-200">
                  <CheckCircle2 className="w-4 h-4 text-green-500" />
                  <AlertDescription className="text-green-700">
                    <strong>{uploadedDocument.filename}</strong> uploaded successfully!
                  </AlertDescription>
                </Alert>
              )}
            </CardContent>
          </Card>

          {/* Settings Section */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Settings className="w-5 h-5" />
                2. Configure Settings
              </CardTitle>
              <CardDescription>
                Choose the tone and style for your video
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div>
                  <label className="text-sm font-medium text-gray-700 mb-2 block">
                    Narration Tone
                  </label>
                  <div className="space-y-2">
                    {TONE_OPTIONS.map((tone) => (
                      <button
                        key={tone.value}
                        onClick={() => setSelectedTone(tone.value)}
                        disabled={!uploadedDocument || isGenerating}
                        className={`w-full text-left p-3 rounded-lg border transition-all ${
                          selectedTone === tone.value
                            ? 'border-primary bg-primary/5'
                            : 'border-gray-200 hover:border-gray-300'
                        } ${(!uploadedDocument || isGenerating) && 'opacity-50 cursor-not-allowed'}`}
                      >
                        <div className="font-medium">{tone.label}</div>
                        <div className="text-sm text-gray-500">{tone.description}</div>
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Action Button */}
        <div className="mt-8 text-center">
          <Button
            size="lg"
            onClick={handleGenerateScenes}
            disabled={!uploadedDocument || isGenerating}
            className="min-w-[250px]"
          >
            {isGenerating ? (
              <>
                <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                Generating Scenes...
              </>
            ) : (
              <>
                Generate Scenes
                <ArrowRight className="w-5 h-5 ml-2" />
              </>
            )}
          </Button>

          {!uploadedDocument && (
            <p className="text-sm text-gray-500 mt-3">
              Upload a document to continue
            </p>
          )}
        </div>

        {/* Pipeline Info */}
        <div className="mt-12 grid grid-cols-5 gap-4 text-center">
          {[
            { step: 1, label: 'Upload', active: true },
            { step: 2, label: 'Plan Scenes', active: !!uploadedDocument },
            { step: 3, label: 'Generate Scripts', active: false },
            { step: 4, label: 'Create Visuals', active: false },
            { step: 5, label: 'Export Video', active: false },
          ].map((item) => (
            <div
              key={item.step}
              className={`p-4 rounded-lg ${
                item.active
                  ? 'bg-primary/10 text-primary'
                  : 'bg-gray-100 text-gray-400'
              }`}
            >
              <div className="text-2xl font-bold mb-1">{item.step}</div>
              <div className="text-sm">{item.label}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default UploadPage;
