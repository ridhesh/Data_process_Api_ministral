"""
QUICK REFERENCE: Text Completions vs Chat Completions

This file demonstrates the exact differences in API format
"""

# ============================================================
# ❌ WRONG: Using /v1/chat/completions for text generation
# ============================================================

WRONG_REQUEST = {
    "model": "NousResearch/Hermes-3-Llama-3.1-8B",
    "messages": [  # ❌ WRONG: This is for chat/conversations
        {"role": "user", "content": "Write a poem about nature:"}
    ],
    "temperature": 0.7,
    "max_tokens": 200
}

# Response would be:
WRONG_RESPONSE = {
    "choices": [
        {
            "message": {  # ❌ Wrapped in message object
                "role": "assistant",
                "content": "The trees stand tall and green..."
            },
            "finish_reason": "stop"
        }
    ]
}

# ============================================================
# ✅ CORRECT: Using /v1/completions for text generation
# ============================================================

CORRECT_REQUEST = {
    "model": "NousResearch/Hermes-3-Llama-3.1-8B",
    "prompt": "Write a poem about nature:",  # ✅ Simple string prompt
    "max_tokens": 200,
    "temperature": 0.7,
    "top_p": 0.9,
    "frequency_penalty": 0.0,
    "presence_penalty": 0.0
}

# Response is cleaner:
CORRECT_RESPONSE = {
    "choices": [
        {
            "text": "The trees stand tall and green...",  # ✅ Plain text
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

# ============================================================
# 📋 TRAINING DATA FORMAT FOR FINE-TUNING
# ============================================================

# File: training_data.jsonl
# Each line is ONE complete example (no newlines within examples)

"""
{"prompt": "What is 2+2? ", "completion": " 4"}
{"prompt": "Write a haiku about trees: ", "completion": " Green leaves dancing soft\nIn the gentle morning breeze\nNature's quiet song"}
{"prompt": "Explain photosynthesis: ", "completion": " Photosynthesis is a process where plants convert sunlight into chemical energy..."}
{"prompt": "Write a short joke: ", "completion": " Why did the scarecrow win an award? He was outstanding in his field!"}
{"prompt": "What are the benefits of exercise? ", "completion": " Exercise provides numerous benefits including improved cardiovascular health, better mood..."}
"""

# ⚠️ IMPORTANT FORMATTING RULES:
# 1. Prompt MUST end with a space: "Write a poem: " ✅  NOT "Write a poem:" ❌
# 2. Completion MUST start with a space: " Here is a poem..." ✅  NOT "Here is a poem..." ❌
# 3. One example per line (JSONL = JSON Lines)
# 4. No newlines within the JSON (unless in the text content properly escaped)
# 5. Valid UTF-8 encoding

# ============================================================
# 🔀 CONVERSION EXAMPLES: Chat to Completion Format
# ============================================================

# ShareGPT conversation (chat format):
SHAREGPT_CONVERSATION = {
    "id": "123456",
    "conversations": [
        {"from": "human", "value": "How do I make a cup of coffee?"},
        {"from": "gpt", "value": "To make a cup of coffee, you need..."},
        {"from": "human", "value": "What if I don't have a coffee maker?"},
        {"from": "gpt", "value": "Without a coffee maker, you can..."}
    ]
}

# Convert to completion format (take first turn):
CONVERTED_TO_COMPLETION = {
    "prompt": "How do I make a cup of coffee? ",
    "completion": " To make a cup of coffee, you need..."
}

# ============================================================
# 💡 PYTHON EXAMPLE: Correct Implementation
# ============================================================

"""
import requests
import json

def generate_text(prompt, api_key="your-api-key"):
    '''Generate text using /v1/completions endpoint'''
    
    response = requests.post(
        "https://llm.qcall.ai/v1/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": "google/gemma-3-4b-it",
            "prompt": prompt,          # ✅ String, not messages array
            "max_tokens": 200,
            "temperature": 0.7,
            "top_p": 0.9
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        generated_text = data["choices"][0]["text"]  # ✅ Access .text directly
        return generated_text
    else:
        print(f"Error: {response.status_code}")
        return None

# Usage:
text = generate_text("Write a short story about a robot: ")
print(text)

# Save for fine-tuning:
training_data = []
prompts = [
    "Write a poem about the ocean: ",
    "Explain machine learning: ",
    "What makes a good teacher? "
]

for prompt in prompts:
    completion = generate_text(prompt)
    training_data.append({
        "prompt": prompt,
        "completion": completion
    })

# Save as JSONL:
with open("training_data.jsonl", "w") as f:
    for example in training_data:
        f.write(json.dumps(example) + "\\n")
"""

# ============================================================
# 📊 COMMON PARAMETER SETTINGS FOR SYNTHETIC DATA
# ============================================================

PARAMETER_PRESETS = {
    "creative": {
        "temperature": 0.9,
        "top_p": 0.95,
        "frequency_penalty": 0.5,
        "presence_penalty": 0.5
    },
    "balanced": {
        "temperature": 0.7,
        "top_p": 0.9,
        "frequency_penalty": 0.0,
        "presence_penalty": 0.0
    },
    "deterministic": {
        "temperature": 0.3,
        "top_p": 0.5,
        "frequency_penalty": -0.5,
        "presence_penalty": 0.0
    }
}

# ============================================================
# ✅ FINE-TUNING CHECKLIST
# ============================================================

FINE_TUNING_CHECKLIST = """
Before you upload your training data:

☐ Data is in JSONL format (one JSON object per line)
☐ Every line has "prompt" and "completion" keys
☐ Every prompt ends with a space
☐ Every completion starts with a space
☐ No newlines within JSON objects
☐ UTF-8 encoding
☐ At least 50 examples (ideally 100+)
☐ Maximum 4096 tokens per example
☐ Valid JSON (test with: python -m json.tool < file.jsonl)

To validate your file:
  python -m json.tool < training_data.jsonl | head

To count lines:
  wc -l training_data.jsonl

To check first example:
  head -1 training_data.jsonl | python -m json.tool
"""

print(FINE_TUNING_CHECKLIST)
