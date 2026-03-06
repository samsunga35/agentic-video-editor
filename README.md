# Agentic Video Editor

A full-stack AI-powered video editing system that transforms documents into engaging videos through an intelligent agent-based pipeline.

## Features

- **Document-to-Video Pipeline**: Upload documents (PDF, DOCX, TXT) and automatically generate video scenes
- **Modular Scene Editing**: Edit any scene independently without affecting others
- **Intelligent Regeneration**: Only regenerate affected components when editing (script → visual + voice + video, visual → video only, etc.)
- **AI-Powered Agents**:
  - **PlannerAgent**: Breaks documents into logical scenes
  - **ScriptAgent**: Generates narration scripts with tone options
  - **FactCheckAgent**: Verifies claims against source document using Pinecone
  - **VisualAgent**: Generates images using Stable Diffusion/Replicate
  - **VoiceAgent**: Creates voice narration with ElevenLabs
  - **EditAgent**: Determines regeneration requirements
- **Background Processing**: Redis + Celery for async image/voice/video generation
- **Real-time Updates**: Job status polling for progress tracking

## Tech Stack

### Backend
- **Framework**: FastAPI (Python)
- **AI/LLM**: LangGraph, LangChain, OpenAI GPT-4
- **Vector DB**: Pinecone for citation grounding
- **Task Queue**: Redis + Celery
- **Video Processing**: MoviePy, FFmpeg
- **Voice**: ElevenLabs API
- **Image Generation**: Replicate/Stable Diffusion

### Frontend
- **Framework**: React + TypeScript + Vite
- **Styling**: Tailwind CSS
- **UI Components**: shadcn/ui
- **State Management**: React Query
- **Routing**: React Router

## Project Structure

```
agentic-video-editor/
├── backend/
│   ├── agents/           # AI agent implementations
│   │   ├── base_agent.py
│   │   ├── planner_agent.py
│   │   ├── script_agent.py
│   │   ├── fact_check_agent.py
│   │   ├── visual_agent.py
│   │   ├── voice_agent.py
│   │   ├── edit_agent.py
│   │   └── agent_controller.py
│   ├── routes/           # FastAPI routes
│   │   └── api.py
│   ├── services/         # Business logic
│   │   └── video_builder.py
│   ├── models/           # Pydantic schemas
│   │   └── schemas.py
│   ├── utils/            # Utilities
│   │   ├── pinecone_utils.py
│   │   ├── redis_utils.py
│   │   └── file_utils.py
│   ├── workers/          # Celery tasks
│   │   ├── celery_app.py
│   │   └── tasks.py
│   ├── main.py           # FastAPI entry point
│   └── config.py         # Configuration
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── pages/        # Page components
│   │   ├── hooks/        # Custom hooks
│   │   ├── services/     # API services
│   │   ├── types/        # TypeScript types
│   │   └── App.tsx       # Main app
│   └── package.json
└── storage/              # Local file storage
    ├── images/
    ├── audio/
    ├── videos/
    └── documents/
```

## Quick Start

### Prerequisites

- Python 3.9+
- Node.js 18+
- Redis server
- FFmpeg

### Environment Variables

Create `.env` files in both backend and frontend directories:

**Backend (.env)**:
```env
OPENAI_API_KEY=your_openai_key
PINECONE_API_KEY=your_pinecone_key
PINECONE_ENVIRONMENT=your_pinecone_env
ELEVENLABS_API_KEY=your_elevenlabs_key
REPLICATE_API_TOKEN=your_replicate_token
REDIS_URL=redis://localhost:6379/0
```

**Frontend (.env)**:
```env
VITE_API_URL=http://localhost:8000/api/v1
```

### Installation

1. **Install Backend Dependencies**:
```bash
cd backend
pip install -r requirements.txt
```

2. **Install Frontend Dependencies**:
```bash
cd frontend
npm install
```

3. **Start Redis**:
```bash
redis-server
```

4. **Start Celery Worker**:
```bash
cd backend
celery -A workers.celery_app worker --loglevel=info
```

5. **Start Backend Server**:
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

6. **Start Frontend Development Server**:
```bash
cd frontend
npm run dev
```

## API Endpoints

### Document Operations
- `POST /api/v1/upload-document` - Upload document
- `POST /api/v1/generate-scenes` - Generate scenes from document
- `POST /api/v1/run-pipeline` - Run full generation pipeline

### Scene Operations
- `GET /api/v1/scenes` - Get all scenes
- `GET /api/v1/scenes/{scene_id}` - Get specific scene
- `POST /api/v1/edit-scene` - Edit scene with selective regeneration
- `POST /api/v1/regenerate-scene` - Regenerate scene components

### Component Generation
- `POST /api/v1/generate-script` - Generate script for scene
- `POST /api/v1/generate-visuals` - Queue visual generation
- `POST /api/v1/generate-voice` - Queue voice generation

### Job Management
- `GET /api/v1/job-status/{job_id}` - Get job status
- `GET /api/v1/project-jobs/{project_id}` - Get project jobs

### Video Export
- `POST /api/v1/export-video` - Export final video
- `GET /api/v1/download-video/{project_id}` - Download exported video

## Pipeline Flow

```
Document Upload
    ↓
PlannerAgent (break into scenes)
    ↓
ScriptAgent (generate narration)
    ↓
FactCheckAgent (verify claims)
    ↓
VisualAgent (generate images) ← Background task
    ↓
VoiceAgent (generate audio) ← Background task
    ↓
VideoBuilder (render clips) ← Background task
    ↓
Export Final Video
```

## Edit Rules

When editing a scene, the system intelligently determines what to regenerate:

| Change | Regenerates |
|--------|-------------|
| Script | Visual + Voice + Video |
| Visual Prompt | Visual + Video |
| Visual Only | Video |
| Voice Only | Video |

This prevents unnecessary recomputation and saves time.

## License

MIT License
