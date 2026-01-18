import os
import re
import time
import asyncio
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Request, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, validator
import httpx

app = FastAPI(title="RAG Solutions Hub API")

# Configuration from Environment
API_KEY = os.getenv('OPENROUTER_API_KEY')
INTERNAL_API_KEY = os.getenv('RLM_INTERNAL_API_KEY', 'security101')
ALLOWED_ORIGINS = os.getenv('ALLOWED_ORIGINS', '*').split(',')

security = HTTPBearer()

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

# Models
FREE_MODELS = [
    'nvidia/nemotron-3-nano-30b-a3b:free',
    'meta-llama/llama-3.3-70b-instruct:free',
    'google/gemini-2.0-flash-exp:free',
    'deepseek/deepseek-r1:free',
    'mistralai/mistral-7b-instruct:free'
]

class HubRequest(BaseModel):
    document: str = Field(..., min_length=1, max_length=1000000)
    query: str = Field(..., min_length=1, max_length=1000)
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    maxTokens: int = Field(1000, ge=100, le=8000)
    recursionDepth: Optional[int] = Field(5, ge=1, le=20)

    @validator('document', 'query')
    def sanitize_strings(cls, v):
        return re.sub(r'[\x00-\x1F\x7F]', '', v)

async def verify_api_key(auth: HTTPAuthorizationCredentials = Depends(security)):
    if auth.credentials != INTERNAL_API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return auth.credentials

@app.get("/health")
async def health():
    return {"status": "ok", "runtime": "cloudflare_edge"}

# --- RLM Logic ---
@app.post("/api/rlm/process")
async def process_rlm(req: HubRequest, _=Depends(verify_api_key)):
    start_time = time.time()
    prompt = f"Context: {req.document[:5000]}\nQuery: {req.query}"
    
    for model in FREE_MODELS:
        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                resp = await client.post(
                    'https://openrouter.ai/api/v1/chat/completions',
                    headers={'Authorization': f'Bearer {API_KEY}'},
                    json={
                        'model': model,
                        'messages': [{'role': 'user', 'content': prompt}],
                        'temperature': req.temperature,
                        'max_tokens': req.maxTokens
                    }
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return {
                        "answer": data['choices'][0]['message']['content'],
                        "stats": {
                            "executionTime": int((time.time() - start_time) * 1000),
                            "inputTokens": data['usage'].get('prompt_tokens', 0),
                            "outputTokens": data['usage'].get('completion_tokens', 0),
                            "recursiveCalls": 1 # Simplified for edge
                        }
                    }
        except:
            continue
    raise HTTPException(status_code=503, detail="All models failed")

# --- RAG Logic (Simplified for Edge) ---
@app.post("/api/rag/process")
async def process_rag(req: HubRequest):
    # Simplified unified RAG logic for production
    start_time = time.time()
    # Simple chunking/search simulation
    chunks = [req.document[i:i+800] for i in range(0, len(req.document), 700)]
    relevant_chunks = [c for c in chunks if req.query.lower() in c.lower()][:3]
    context = "\n".join(relevant_chunks) if relevant_chunks else chunks[0]
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            'https://openrouter.ai/api/v1/chat/completions',
            headers={'Authorization': f'Bearer {API_KEY}'},
            json={
                'model': 'nvidia/nemotron-3-nano-30b-a3b:free',
                'messages': [{'role': 'user', 'content': f"Context: {context}\nQuery: {req.query}"}],
                'temperature': req.temperature,
                'max_tokens': req.maxTokens
            }
        )
        if resp.status_code != 200:
            raise HTTPException(status_code=resp.status_code, detail="RAG failed")
        
        data = resp.json()
        return {
            "answer": data['choices'][0]['message']['content'],
            "method": "Production Edge RAG",
            "stats": {
                "execution_time": round(time.time() - start_time, 2),
                "input_tokens": data['usage'].get('prompt_tokens', 0),
                "output_tokens": data['usage'].get('completion_tokens', 0)
            }
        }
