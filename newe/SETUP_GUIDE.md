# RLM SETUP GUIDE

## Quick Start (5 minutes)

### 1. Get API Key
- Visit https://openrouter.ai/
- Sign up (free, includes $1 credit)
- Get API key from dashboard (format: `sk-or-v1-...`)

### 2. Setup Environment (Local Dev)

```bash
# Create directory
mkdir rlm-showcase && cd rlm-showcase

# Create Python virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate
# On Windows: venv\Scripts\activate

# Install dependencies
pip install fastapi uvicorn httpx pydantic python-multipart

# Create .env file with your key
echo "OPENROUTER_API_KEY=sk-or-v1-YOUR-KEY-HERE" > .env

# Export the key (or source .env)
export OPENROUTER_API_KEY=sk-or-v1-YOUR-KEY-HERE
```

### 3. Run Server

Copy the `rlm_server.py` file to your directory, then:

```bash
python rlm_server.py
```

Server will start at: **http://localhost:8000**

Check health:
```bash
curl http://localhost:8000/health
```

### 4. Test Frontend

In another terminal:

```bash
# Copy index.html to frontend/ directory
mkdir frontend
# (place index.html here)

cd frontend
python -m http.server 8080
```

Open browser: **http://localhost:8080**

## Test the System

```bash
curl -X POST http://localhost:8000/api/rlm/process \
  -H "Content-Type: application/json" \
  -d '{
    "document": "The MIT RLM paper shows how to process 10 million tokens.",
    "query": "How many tokens can be processed?",
    "temperature": 0.7,
    "maxTokens": 500,
    "recursionDepth": 3
  }'
```

## Deploy to Cloudflare

### Prerequisites
- Node.js 18+
- npm

### Step 1: Install Wrangler

```bash
npm install -g wrangler
wrangler login
```

### Step 2: Create Backend Structure

```bash
mkdir -p backend/src

# Create package.json
cat > backend/package.json << 'EOF'
{
  "name": "rlm-worker",
  "version": "1.0.0",
  "scripts": {
    "deploy": "wrangler deploy",
    "dev": "wrangler dev"
  },
  "devDependencies": {
    "wrangler": "^3.54.0",
    "hono": "^4.0.10"
  }
}
EOF

# Create wrangler.toml
cat > backend/wrangler.toml << 'EOF'
name = "rlm-showcase-worker"
main = "src/index.ts"
compatibility_date = "2025-01-18"
account_id = "YOUR_ACCOUNT_ID"  # Get from Cloudflare dashboard
EOF
```

### Step 3: Create Worker Code

Create `backend/src/index.ts`:

```typescript
import { Hono } from 'hono';
import { cors } from 'hono/cors';

const app = new Hono();
app.use('*', cors({ origin: '*' }));

const FREE_MODELS = [
  'nvidia/nemotron-3-nano-30b-a3b:free',
  'meta-llama/llama-4-maverick:free',
  'deepseek/deepseek-r1:free'
];

app.get('/health', (c) => c.json({ status: 'ok' }));

app.get('/api/models', (c) => {
  return c.json({ free_models: FREE_MODELS.map(m => ({ id: m, cost: 0 })) });
});

app.post('/api/rlm/process', async (c) => {
  const body = await c.req.json();
  const { document, query, temperature = 0.7, maxTokens = 2000 } = body;

  if (!document || !query) {
    return c.json({ error: 'Missing inputs' }, { status: 400 });
  }

  const apiKey = c.env.OPENROUTER_API_KEY;
  if (!apiKey) {
    return c.json({ error: 'API key not configured' }, { status: 500 });
  }

  const prompt = `Analyze: ${query}\n\nDocument:\n${document.substring(0, 3000)}...`;

  try {
    const response = await fetch('https://openrouter.ai/api/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${apiKey}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        model: FREE_MODELS[0],
        messages: [{ role: 'user', content: prompt }],
        temperature,
        max_tokens: maxTokens
      })
    });

    const data = await response.json();
    const answer = data.choices?.[0]?.message?.content || '';

    return c.json({
      answer,
      content: answer,
      stats: {
        inputTokens: data.usage?.prompt_tokens || 0,
        outputTokens: data.usage?.completion_tokens || 0,
        estimatedCost: 0,
        recursiveCalls: 0,
        executionTime: 0
      }
    });
  } catch (error) {
    return c.json({ error: String(error) }, { status: 503 });
  }
});

export default app;
```

### Step 4: Deploy

```bash
cd backend

# Install dependencies
npm install

# Set API key secret
wrangler secret put OPENROUTER_API_KEY
# Paste your key when prompted

# Deploy
npm run deploy

# Note the URL: https://rlm-showcase-worker.YOUR-ACCOUNT.workers.dev
```

### Step 5: Deploy Frontend

```bash
cd frontend

# Deploy static files
wrangler pages deploy .
# Follow prompts to create project
```

## Update Frontend API Endpoint

Edit `index.html` in frontend folder. Find this line:

```javascript
const API_ENDPOINT = 'http://localhost:8000';
```

Change to your Cloudflare Worker URL:

```javascript
const API_ENDPOINT = 'https://rlm-showcase-worker.YOUR-ACCOUNT.workers.dev';
```

Then redeploy:

```bash
wrangler pages deploy .
```

## Troubleshooting

### "API key not configured"
```bash
# Local:
export OPENROUTER_API_KEY=sk-or-v1-YOUR-KEY

# Cloudflare:
wrangler secret put OPENROUTER_API_KEY
wrangler secret list  # Verify
```

### CORS errors
- Check your API endpoint URL is correct
- Verify Worker is running: `curl https://YOUR-WORKER.workers.dev/health`
- Clear browser cache

### Models not responding
- Verify API key on OpenRouter dashboard
- Check OpenRouter status page
- Try different model in fallback list

### Slow responses
- First call may be slower (cold start)
- Check OpenRouter API status
- Monitor recursion depth (increase for more thorough analysis)

## Next Steps

1. ✅ Test locally with Python server
2. ✅ Verify with curl requests
3. ✅ Test frontend UI
4. ✅ Deploy to Cloudflare
5. ✅ Share GitHub repo
6. ✅ Add to portfolio

## Resources

- OpenRouter: https://openrouter.ai/
- Cloudflare Workers: https://developers.cloudflare.com/workers/
- MIT Paper: https://arxiv.org/abs/2512.24601
- Hono: https://hono.dev/

## Support

If stuck, check:
- Terminal error messages
- Browser console (F12)
- Cloudflare dashboard logs
- OpenRouter API response
