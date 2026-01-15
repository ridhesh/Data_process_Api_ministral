import pandas as pd
import json
import requests
from datetime import datetime
from pathlib import Path
import time

# API Configuration
API_URL = "https://llm.qcall.ai/v1/completions"
API_KEY = "your-api-key-here"  # Replace with your actual API key
MODEL = "NousResearch/Hermes-3-Llama-3.1-8B"

# Load parquet file
def load_parquet_data(parquet_path):
    """Load questions and answers from parquet file"""
    try:
        df = pd.read_parquet(parquet_path)
        print(f"✓ Loaded parquet file with {len(df)} records")
        return df
    except Exception as e:
        print(f"✗ Error loading parquet file: {e}")
        return None

# Generate API responses
def generate_api_response(prompt):
    """Call API to generate response for given prompt"""
    try:
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": MODEL,
            "prompt": prompt + " ",
            "temperature": 0.7,
            "max_tokens": 300,
            "top_p": 0.9
        }
        
        response = requests.post(API_URL, json=payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["text"].strip()
        else:
            return None
            
    except Exception as e:
        return None

# Process questions and get answers
def process_questions_with_api(df, max_questions=None, save_every=5):
    """Process questions from dataframe and get API responses with checkpoint saving"""
    
    if max_questions:
        df = df.head(max_questions)
    
    results = []
    total = len(df)
    checkpoint_file = "parquet_qa_checkpoint.json"
    
    # Load existing progress if available
    if Path(checkpoint_file).exists():
        with open(checkpoint_file, 'r', encoding='utf-8') as f:
            results = json.load(f)
        print(f"✓ Resumed from checkpoint: {len(results)} already processed")
        start_idx = len(results)
    else:
        start_idx = 0
    
    for idx in range(start_idx, total):
        row = df.iloc[idx]
        
        question = row.get('Question', '')
        original_answer = row.get('Answer', '')
        
        if not question:
            continue
        
        print(f"[{idx+1}/{total}] {question[:60]}...", end=" ", flush=True)
        
        # Get API response
        api_response = generate_api_response(question)
        
        result = {
            "id": idx + 1,
            "question": question,
            "original_answer": original_answer,
            "api_response": api_response,
            "timestamp": datetime.now().isoformat(),
            "model": MODEL
        }
        
        results.append(result)
        
        if api_response:
            print("✓", flush=True)
        else:
            print("⚠", flush=True)
        
        # Save checkpoint every N questions
        if (idx + 1) % save_every == 0:
            with open(checkpoint_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False)
            print(f"  → Checkpoint saved ({idx+1}/{total})")
        
        time.sleep(0.5)  # Rate limiting
    
    # Remove checkpoint on successful completion
    if Path(checkpoint_file).exists():
        Path(checkpoint_file).unlink()
    
    return results

# Save results in multiple formats
def save_results(results, output_dir="."):
    """Save results in JSON, JSONL, TXT, CSV, and Markdown formats"""
    
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 1. Save as JSON
    json_file = output_path / f"parquet_qa_results_{timestamp}.json"
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"✓ JSON: {json_file.name}")
    
    # 2. Save as JSONL (fine-tuning format)
    jsonl_file = output_path / f"parquet_qa_results_{timestamp}.jsonl"
    with open(jsonl_file, 'w', encoding='utf-8') as f:
        for result in results:
            training_record = {
                "prompt": result['question'] + " ",
                "completion": " " + (result['api_response'] or result['original_answer'])
            }
            f.write(json.dumps(training_record, ensure_ascii=False) + '\n')
    print(f"✓ JSONL: {jsonl_file.name} (ready for fine-tuning)")
    
    # 3. Save as CSV
    csv_file = output_path / f"parquet_qa_results_{timestamp}.csv"
    df_results = pd.DataFrame(results)
    df_results.to_csv(csv_file, index=False, encoding='utf-8')
    print(f"✓ CSV: {csv_file.name}")
    
    # 4. Save as Markdown
    md_file = output_path / f"parquet_qa_results_{timestamp}.md"
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write("# Parquet Q&A Results with API Responses\n\n")
        f.write(f"**Total:** {len(results)} | **Model:** {MODEL}\n\n")
        
        for result in results:
            f.write(f"## Q{result['id']}: {result['question']}\n\n")
            f.write(f"**API Response:**\n{result['api_response'] or result['original_answer']}\n\n")
    
    print(f"✓ Markdown: {md_file.name}")
    
    return {
        "json": json_file,
        "jsonl": jsonl_file,
        "csv": csv_file,
        "md": md_file
    }

# Display summary
def display_summary(results):
    """Display summary of results"""
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Total Questions Processed: {len(results)}")
    
    api_responses = [r for r in results if r.get('api_response')]
    print(f"API Responses Received: {len(api_responses)}/{len(results)}")
    
    if len(results) > 0:
        success_rate = (len(api_responses)/len(results)*100)
        print(f"Success Rate: {success_rate:.1f}%")
        
        total_words = sum(len(r.get('api_response', '').split()) for r in results if r.get('api_response'))
        print(f"Total Words Generated: {total_words}")
    
    print("=" * 80)

# Main function
def main():
    print("=" * 80)
    print("PARQUET Q&A PROCESSOR WITH API RESPONSES")
    print("=" * 80 + "\n")
    
    # Load parquet file
    parquet_path = r"C:\Users\Lenovo\Downloads\train-00000-of-00001.parquet"
    
    df = load_parquet_data(parquet_path)
    if df is None:
        return
     
    # Process first 10 questions (change max_questions to process more)
    print("\nProcessing questions with API...")
    print("=" * 80)
    
    results = process_questions_with_api(df, max_questions=10, save_every=5)
    
    # Save results
    print("\n" + "=" * 80)
    print("SAVING RESULTS")
    print("=" * 80)
    
    output_dir = r"C:\Users\Lenovo\OneDrive\Desktop\LLM"
    files = save_results(results, output_dir)
    
    # Display summary
    display_summary(results)

if __name__ == "__main__":
    main()
