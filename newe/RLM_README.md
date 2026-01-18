# RLM Showcase - Recursive Language Models Portfolio Project

A **production-ready, full-stack implementation** of MIT's Recursive Language Models research.

## Quick Overview

- **What it does**: Process documents up to 10 MILLION tokens (no context limit)
- **Tech**: TypeScript (backend) + HTML/JS (frontend) + Python (local dev)
- **Cost**: $0 (free models + free Cloudflare)
- **Deploy**: Cloudflare Workers + Pages
- **Based on**: MIT Paper (arxiv:2512.24601)

## Project Contents

### Files Included

```
Frontend: index.html (complete UI)
Backend: 
  - index.ts (Cloudflare Worker)
  - rlm.ts (RLM processor)
  - wrangler.toml (config)
  - tsconfig.json
  - package.json

Local Dev:
  - rlm_server.py (Python FastAPI server)
  - requirements.txt

Config:
  - .gitignore
  - .env.example

Docs:
  - SETUP.md (installation guide)
  - ARCHITECTURE.md (technical details)
```

## Quick Start (Local Dev)

### 1. Requirements
- Python 3.9+
- OpenRouter API key (free account at https://openrouter.ai)

### 2. Setup
```bash
# Create directory
mkdir rlm-showcase && cd rlm-showcase

# Create Python environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies (see requirements.txt)
pip install fastapi uvicorn httpx pydantic python-multipart

# Create .env file with your OpenRouter key
echo "OPENROUTER_API_KEY=sk-or-v1-YOUR-KEY" > .env

# Run server
python rlm_server.py
```

Server runs at: http://localhost:8000

### 3. Test Frontend
```bash
# In another terminal, serve the HTML
cd frontend
python -m http.server 8080
```

Open: http://localhost:8080

## Deployment to Cloudflare

### 1. Install Wrangler
```bash
npm install -g wrangler
wrangler login
```

### 2. Deploy Worker
```bash
cd backend
npm install
wrangler secret put OPENROUTER_API_KEY
wrangler deploy
```

### 3. Deploy Pages
```bash
cd frontend
wrangler pages deploy .
```

## How RLM Works

```
User uploads large document + query
    ↓
Worker builds RLM prompt (Python environment strategy)
    ↓
LLM receives prompt with instructions to:
  - Search document strategically (not load all)
  - Use regex for targeted matching
  - Recursively analyze relevant sections
  - Combine findings without summarization
    ↓
Model processes via OpenRouter (with auto-fallback)
    ↓
Results returned with full fidelity (no info loss)
```

## Key Features

✅ Process 10M+ tokens (no limit)
✅ Free models (Nemotron, Llama, DeepSeek)
✅ Smart model fallback
✅ Recursive analysis
✅ Production error handling
✅ Real-time stats
✅ $0 cost

## Technology Stack

**Frontend**
- HTML5 (semantic)
- Tailwind CSS (responsive)
- Vanilla JavaScript (no framework)

**Backend (Cloudflare)**
- TypeScript
- Hono framework
- Edge computing

**Local Dev**
- Python 3.9+
- FastAPI
- AsyncIO

**LLM**
- OpenRouter API
- Free models (auto-fallback)

## Documentation

See separate files for:
- **SETUP.md** - Complete installation and deployment guide
- **ARCHITECTURE.md** - System design and implementation details
- Full code files below

## Cost

| Component | Cost |
|-----------|------|
| Models | $0 (free tier) |
| Cloudflare Workers | $0 (100k req/day free) |
| Cloudflare Pages | $0 (unlimited) |
| Domain | Optional ($10-15/year) |
| **Total** | **$0/month** |

## Next Steps

1. Copy code files to your machine
2. Follow SETUP.md
3. Test locally with Python server
4. Deploy to Cloudflare
5. Share on GitHub/LinkedIn as portfolio piece

---

**Status**: Production Ready  
**License**: MIT  
**Created**: January 18, 2025
