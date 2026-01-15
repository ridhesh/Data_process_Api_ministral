# OpenAI-Compatible API Endpoints Guide

## Difference Between Chat and Text Completions

### 1. `/v1/chat/completions` (Chat-Based)
Used for **conversational responses** with message history.

**Request Format:**
```json
{
  "model": "NousResearch/Hermes-3-Llama-3.1-8B",
  "messages": [
    {"role": "user", "content": "Hello, how are you?"},
    {"role": "assistant", "content": "I'm doing well..."}
  ],
  "temperature": 0.7,
  "max_tokens": 200
}
```

**Response:**
```json
{
  "choices": [
    {
      "message": {"role": "assistant", "content": "Generated text here..."},
      "finish_reason": "stop"
    }
  ]
}
```

---

### 2. `/v1/completions` (Text-Based) ✅ **YOUR USE CASE**
Used for **raw text generation** from a simple prompt (no conversation context).

**Request Format:**
```json
{
  "model": "NousResearch/Hermes-3-Llama-3.1-8B",
  "prompt": "Write a poem about the ocean",
  "max_tokens": 200,
  "temperature": 0.7,
  "top_p": 0.9,
  "frequency_penalty": 0.0,
  "presence_penalty": 0.0
}
```

**Response:**
```json
{
  "choices": [
    {
      "text": "Generated text here...",
      "finish_reason": "stop",
      "index": 0
    }
  ],
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 50,
    "total_tokens": 60
  }
}
```

---

## API Endpoint Reference

| Endpoint | Purpose | Use Case |
|----------|---------|----------|
| `/v1/completions` | Raw text generation | Creating synthetic data, simple prompts |
| `/v1/chat/completions` | Conversational AI | Multi-turn conversations, context-aware |
| `/v1/models` | List available models | Check what models are available |
| `/v1/fine-tunes` | Create fine-tuning jobs | Fine-tune models with your data |
| `/v1/fine-tunes/{id}` | Check fine-tune status | Monitor training progress |

---

## Key Parameters for `/v1/completions`

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `model` | string | required | Model identifier |
| `prompt` | string | required | Input text prompt |
| `max_tokens` | integer | 16 | Max tokens to generate (1-2000) |
| `temperature` | float | 1.0 | Creativity (0.0-2.0) |
| `top_p` | float | 1.0 | Nucleus sampling (0.0-1.0) |
| `n` | integer | 1 | Number of completions to generate |
| `stop` | string/array | null | Stop sequence(s) |
| `frequency_penalty` | float | 0.0 | Reduce repetition (-2.0-2.0) |
| `presence_penalty` | float | 0.0 | Encourage new topics (-2.0-2.0) |

---

## Minimal Example (Python)

```python
import requests
import json

API_URL = "https://llm.qcall.ai/v1/completions"
MODEL = "google/gemma-3-4b-it"

def generate_text(prompt, max_tokens=200):
    """Generate text using /v1/completions endpoint"""
    try:
        response = requests.post(
            API_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "max_tokens": max_tokens,
                "temperature": 0.7,
                "top_p": 0.9
            },
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["text"]
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Connection Error: {e}"

# Test it
prompt = "Write a short story about a robot:"
generated = generate_text(prompt)
print(generated)
```

---

## Fine-Tuning Workflow

### Step 1: Prepare Training Data (JSONL format)
Each line is a complete training example:
```jsonl
{"prompt": "What is 2+2?", "completion": " 4"}
{"prompt": "Write a poem:", "completion": " Roses are red..."}
```

### Step 2: Upload Training File
```bash
curl -X POST "https://llm.qcall.ai/v1/files" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -F "file=@training_data.jsonl" \
  -F "purpose=fine-tune"
```

### Step 3: Create Fine-Tuning Job
```bash
curl -X POST "https://llm.qcall.ai/v1/fine-tunes" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "training_file": "file-xxxxx",
    "model": "google/gemma-3-4b-it",
    "n_epochs": 3,
    "batch_size": 4,
    "learning_rate_multiplier": 0.1
  }'
```

### Step 4: Monitor Training
```bash
curl "https://llm.qcall.ai/v1/fine-tunes/{job_id}" \
  -H "Authorization: Bearer YOUR_API_KEY"
```

### Step 5: Use Fine-Tuned Model
```python
response = requests.post(
    API_URL,
    json={
        "model": "google/gemma-3-4b-it:ft-custom-xxxx",  # Your fine-tuned model
        "prompt": "Your prompt here",
        "max_tokens": 200
    }
)
```

---

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| 401 Unauthorized | Check your API key is correct and valid |
| 404 Not Found | Verify the endpoint URL is correct |
| 429 Too Many Requests | Implement rate limiting and retry logic |
| Timeout errors | Increase timeout or use streaming |
| Invalid JSON | Ensure all strings are properly escaped |

