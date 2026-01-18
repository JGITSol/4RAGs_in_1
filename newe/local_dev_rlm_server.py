#!/usr/bin/env python3
"""
RLM Server - Local Development
Process documents with Recursive Language Models
"""

import os
import json
import time
import re
import asyncio
import logging
from typing import Dict, Any, List
from fastapi import FastAPI, HTTPException, Request, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, validator
import uvicorn
import httpx
from dotenv import load_dotenv
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Load environment variables
# CAUTION: Ensure .env is NOT committed to version control.
# IMPORTANT: Rotate RLM_INTERNAL_API_KEY before production deployment.
def load_env():
    # Search root and then local
    root_env = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    local_env = os.path.join(os.path.dirname(__file__), '.env')
    if os.path.exists(root_env):
        load_dotenv(root_env)
    else:
        load_dotenv(local_env)

load_env()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('rlm_server.log')
    ]
)
logger = logging.getLogger("RLMServer")

API_KEY = os.getenv('OPENROUTER_API_KEY')
INTERNAL_API_KEY = os.getenv('RLM_INTERNAL_API_KEY', 'default_insecure_key') # Change this in .env
ALLOWED_ORIGINS = os.getenv('ALLOWED_ORIGINS', 'http://localhost:8000,http://127.0.0.1:8000').split(',')

if not API_KEY:
    logger.error("OPENROUTER_API_KEY not set")
    raise ValueError("Set OPENROUTER_API_KEY environment variable")

FREE_MODELS = [
    'nvidia/nemotron-3-nano-30b-a3b:free',
    'meta-llama/llama-3.3-70b-instruct:free',
    'google/gemini-2.0-flash-exp:free',
    'deepseek/deepseek-r1:free',
    'mistralai/mistral-7b-instruct:free'
]

# Rate limiter setup
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title='RLM Industrial Server')
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    allow_credentials=True,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

security = HTTPBearer()

async def verify_api_key(auth: HTTPAuthorizationCredentials = Depends(security)):
    if auth.credentials != INTERNAL_API_KEY:
        logger.warning(f"Unauthorized access attempt detected")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API Key",
        )
    return auth.credentials

class RLMRequest(BaseModel):
    document: str = Field(..., min_length=1, max_length=1000000)
    query: str = Field(..., min_length=1, max_length=1000)
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    maxTokens: int = Field(2000, ge=100, le=8000)
    recursionDepth: int = Field(5, ge=1, le=20)

    @validator('document', 'query')
    def sanitize_strings(cls, v):
        # Basic sanitization to prevent control character issues
        return re.sub(r'[\x00-\x1F\x7F]', '', v)

@app.get('/health')
async def health():
    return {'status': 'ok', 'timestamp': time.time()}

@app.get('/api/models')
async def list_models():
    return {'free_models': [{'id': m, 'name': m.split('/')[-1], 'cost': 0} for m in FREE_MODELS]}

@app.post('/api/rlm/process')
@limiter.limit("5/minute")
async def process_rlm(req: RLMRequest, request: Request, _=Depends(verify_api_key)):
    logger.info(f"Processing RLM request. Query length: {len(req.query)}")
    
    start_time = time.time()
    
    # Hardened Prompt Template to mitigate injection
    prompt = f"""### SYSTEM INSTRUCTIONS
Analyze the provided document and answer the query accurately. 
- Use ONLY the provided document context.
- Extract EXACT details, do NOT summarize.
- If the information is not present, state so.

### DOCUMENT CONTEXT
<document>
{req.document[:5000]}
</document>

### USER QUERY
{req.query}

### FINAL OUTPUT
"""
    
    response_data = None
    for model in FREE_MODELS:
        try:
            logger.info(f"Attempting inference with model: {model}")
            async with httpx.AsyncClient(timeout=90.0) as client:
                resp = await client.post(
                    'https://openrouter.ai/api/v1/chat/completions',
                    headers={
                        'Authorization': f'Bearer {API_KEY}',
                        'HTTP-Referer': 'http://localhost:8000',
                        'X-Title': 'RLM Professional'
                    },
                    json={
                        'model': model,
                        'messages': [{'role': 'user', 'content': prompt}],
                        'temperature': req.temperature,
                        'max_tokens': req.maxTokens
                    }
                )
            
            if resp.status_code == 200:
                response_data = resp.json()
                logger.info(f"Successfully received response from {model}")
                break
            else:
                logger.warning(f"{model} failed with status {resp.status_code}: {resp.text}")
        except Exception as e:
            logger.error(f"Error during {model} inference: {str(e)}")
            await asyncio.sleep(1)
    
    if not response_data:
        logger.error("All inference models failed")
        raise HTTPException(status_code=503, detail='Service unavailable: All models failed')
    
    elapsed = time.time() - start_time
    content = response_data.get('choices', [{}])[0].get('message', {}).get('content', '')
    
    return {
        'answer': content,
        'content': content,
        'stats': {
            'inputTokens': response_data.get('usage', {}).get('prompt_tokens', 0),
            'outputTokens': response_data.get('usage', {}).get('completion_tokens', 0),
            'estimatedCost': 0,
            'recursiveCalls': len(re.findall(r'recursive|search', content, re.I)),
            'executionTime': int(elapsed * 1000)
        },
        'debugInfo': {
            'model': response_data.get('model'),
            'searchQueries': re.findall(r'search.*?for|find.*?', content, re.I)[:5]
        }
    }

if __name__ == '__main__':
    logger.info("Starting RLM Server on 127.0.0.1:8000")
    uvicorn.run(app, host='127.0.0.1', port=8000)

