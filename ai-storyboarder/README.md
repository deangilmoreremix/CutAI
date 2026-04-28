# AI Storyboarder - Higgsfield Application

AI-powered storyboard creation and film analysis application for the Higgsfield ecosystem.

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com)

## 🚀 Features

- **AI Script Generation**: Create screenplays from genre + premise
- **Scene Analysis**: Camera angles, mood scoring, soundtrack suggestions
- **Storyboard Canvas**: Drag-and-drop scene management
- **Visual Timeline**: Interactive scene connections
- **Analysis Dashboard**: Charts and breakdown panels
- **Export System**: JSON and PDF exports
- **Project Management**: Full CRUD operations

## 🚀 Quick Start

### Prerequisites
- Node.js 18+ and Python 3.11+
- Groq API key (for AI features)
- Replicate API token (for image generation)

### Installation

```bash
# Install all dependencies
npm run install:all

# Or manually:
npm install                    # Root dependencies
cd frontend && npm install     # Frontend dependencies
cd ../backend && pip install -r requirements.txt  # Backend dependencies
```

### Development

```bash
# Start both frontend and backend in development mode
npm run dev

# Or run separately:
npm run dev:backend    # Backend on http://localhost:8000
npm run dev:frontend   # Frontend on http://localhost:5173
```

### Production Build

```bash
# Build frontend for production
npm run build

# Start production server
npm start
```

## 🚀 Deployment

### Netlify (Frontend) + Railway/Supabase (Backend)

1. **Frontend**: Deploy to Netlify using the `netlify.toml` configuration
2. **Backend**: Deploy to Railway, Fly.io, or use Supabase Edge Functions
3. **Database**: Use Supabase PostgreSQL or keep SQLite for simple deployments

### Environment Variables (Production)

```bash
# Database (Supabase PostgreSQL)
DATABASE_URL=postgresql+asyncpg://postgres:password@db.your-project-id.supabase.co:5432/postgres

# API Keys
GROQ_API_KEY=your_groq_api_key
REPLICATE_API_TOKEN=your_replicate_token

# CORS Origins (add your Netlify domain)
CORS_ORIGINS=https://your-netlify-site.netlify.app
```

## 📁 Application Structure

```
ai-storyboarder/
├── backend/              # FastAPI backend
│   ├── main.py          # API server
│   ├── config.py        # Configuration
│   ├── models/          # Database models
│   ├── services/        # AI services
│   └── routers/         # API endpoints
├── frontend/             # React frontend
│   ├── src/             # Source code
│   ├── dist/            # Built application
│   └── package.json     # Dependencies
├── package.json         # Root package.json
├── Procfile             # Backend deployment (Railway/Fly.io)
├── netlify.toml         # Frontend deployment (Netlify)
└── README.md           # This file
```

## 🔧 Configuration

### Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
# Required API keys
GROQ_API_KEY=your_groq_api_key
REPLICATE_API_TOKEN=your_replicate_token

# Optional configurations
LLM_PROVIDER=groq          # or 'local' for Ollama
IMAGE_PROVIDER=replicate   # or 'local' for SD 1.5
DATABASE_URL=sqlite+aiosqlite:///./ai_storyboarder.db
```

## 🤝 Integration

This application is designed to be integrated into the Higgsfield ecosystem. Place this directory in your main Higgsfield repository under `/apps/ai-storyboarder/` or similar structure.

## 📝 License

MIT License - see LICENSE file for details. 
 
