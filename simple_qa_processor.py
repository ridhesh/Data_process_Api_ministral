import pandas as pd
import requests
import random
import os
from datetime import datetime
from pathlib import Path
import time
import re
import unicodedata
import concurrent.futures
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# API Configuration
API_URL = "https://llm.qcall.ai/v1/chat/completions"
API_KEY = "your-api-key-here"  # Replace with your actual API key
MODEL = "NousResearch/Hermes-3-Llama-3.1-8B"

# Load parquet file
def load_parquet_data(parquet_path):
    """Load questions from parquet file"""
    try:
        df = pd.read_parquet(parquet_path)
        print(f"✓ Loaded parquet file with {len(df)} records")
        return df
    except Exception as e:
        print(f"✗ Error loading parquet file: {e}")
        return None

# Generate API response
def generate_api_response(prompt, max_retries=10, backoff_factor=1.0, timeout=40):
    """Call API to generate response for given prompt with robust retries."""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 300,
        "top_p": 0.9,
        "n": 1  # Optimization: Request single response for speed
    }

    # Configure robust retry strategy
    retry_strategy = Retry(
        total=max_retries,
        backoff_factor=backoff_factor,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["POST"],
        raise_on_status=False
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session = requests.Session()
    session.mount("https://", adapter)
    session.mount("http://", adapter)

    try:
        # Session handles retries automatically for connection errors
        response = session.post(API_URL, json=payload, headers=headers, timeout=timeout)

        if response.status_code == 200:
            result = response.json()

            # Check if we have choices
            if "choices" not in result:
                print(f"\n✗ No choices in response")
                return None

            choices = result.get("choices", [])

            # If multiple responses, concatenate them
            if len(choices) > 1:
                responses = []
                for choice in choices:
                    message = choice.get("message", {})
                    text = message.get("content", "").strip()
                    if text:
                        responses.append(text)
                concatenated = " | ".join(responses)
                return concatenated if validate_response(concatenated) else None

            # Single response
            if len(choices) == 1:
                message = choices[0].get("message", {})
                text = message.get("content", "").strip()
                # Debug: Show raw response
                print(f"\n[DEBUG API] {text[:100]}..." if text else "[DEBUG API] Empty response")
                return text if validate_response(text) else None

            print(f"\n✗ No choices returned from API")
            return None

        # Handle non-200 responses
        print(f"\n! API Failed after retries: Status {response.status_code} - {response.text}")
        return None

    except Exception as e:
        print(f"\n! Critical Request Error: {e}")
        return None
    finally:
        session.close()

# Validate response before saving
def validate_response(response_text):
    """Validate API response before saving"""
    try:
        # Check 1: Response should not be empty
        if not response_text or len(response_text.strip()) == 0:
            print(f"\n✗ Validation: Response is empty")
            return False
        
        # Check 2: Response should have minimum length (at least 5 characters)
        if len(response_text.strip()) < 5:
            print(f"\n✗ Validation: Response too short (< 5 chars)")
            return False
        
        # Check 3: Response should not be too long (max 5000 characters)
        if len(response_text.strip()) > 5000:
            print(f"\n✗ Validation: Response too long (> 5000 chars)")
            return False
        
        # Check 4: Response should contain at least some text (not just numbers)
        if response_text.replace(" ", "").isdigit():
            print(f"\n✗ Validation: Response is only numbers")
            return False
        
        # Check 5: Response should not be just special characters
        if not any(c.isalnum() for c in response_text):
            print(f"\n✗ Validation: Response has no alphanumeric characters")
            return False
        
        # All validations passed
        return True
        
    except Exception as e:
        print(f"\n✗ Validation exception: {e}")
        return False



def clean_response(response_text):
    try:
        text = response_text or ""

        # Remove HTML tags
        text = re.sub(r'<[^>]+>', ' ', text)

        # Replace colons with comma
        text = text.replace(':', ',')

        # Remove underscore
        text = text.replace('_', '')

        # Remove invalid unicode replacement character
        text = text.replace('\ufffd', '')

        # Remove emojis (supplementary plane)
        text = re.sub(r"[\U00010000-\U0010ffff]", '', text)

        # Remove common BMP emoji/symbol ranges
        text = re.sub(r"[\u2600-\u27BF\uE000-\uF8FF]", '', text)

        # Normalize commas
        text = re.sub(r',+', ',', text)
        text = re.sub(r'\s*,\s*', ', ', text)

        # Collapse multiple spaces
        text = re.sub(r'\s{2,}', ' ', text)

        return text.strip(' ,')

    except Exception:
        return response_text

# Process questions and get answers
def process_questions(df, max_questions=None, output_dir=None):
    """Process questions and get API responses using parallel processing."""

    if max_questions:
        df = df.head(max_questions)

    total = len(df)
    results = []

    # prepare output csv file path (timestamped) and check for existing answers
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    if output_dir:
        output_path = Path(output_dir)
    else:
        output_path = Path.cwd()
    output_path.mkdir(parents=True, exist_ok=True)

    # Detect existing answers_* CSV and resume from the latest
    existing_files = sorted(output_path.glob('answers_*.csv'), key=lambda p: p.stat().st_mtime)
    if existing_files:
        latest_csv = existing_files[-1]
        try:
            saved_df = pd.read_csv(latest_csv, encoding='utf-8-sig')
            max_saved_id = int(saved_df['ID'].max()) if 'ID' in saved_df.columns and len(saved_df) > 0 else 0
            csv_file = latest_csv
            print(f"\nResuming: found existing file {latest_csv.name} with max saved ID={max_saved_id}")
        except Exception:
            max_saved_id = 0
            csv_file = output_path / f"answers_{ts}.csv"
            print(f"\nFound existing CSV but failed to read; will create new file {csv_file.name}")
    else:
        max_saved_id = 0
        csv_file = output_path / f"answers_{ts}.csv"

    print(f"\nProcessing {total} questions... (saving to {csv_file.name})")
    print("=" * 80)
    
    # Determine question column index
    try:
        if 'Question' in df.columns:
            question_idx = df.columns.get_loc('Question')
        else:
            question_idx = 0
    except:
        question_idx = 0

    # Thread pool for parallel processing
    MAX_WORKERS = 5
    
    # Function to process a single row
    def process_row(row_tuple):
        # row_tuple is (row_num, row)
        row_num, row = row_tuple
        
        # Determine question content
        try:
            question = row[question_idx]
        except:
             question = ""
             
        if not question: 
            return None

        print(f"[{row_num}/{total}] Processing...", end=" ", flush=True)
        answer = generate_api_response(question)
        
        if answer:
            clean = clean_response(answer)
            return {
                "ID": row_num,
                "ANSWER": clean if clean else ""
            }
        return None

    # Filter rows to process
    rows_to_process = []
    for row_num, row in enumerate(df.itertuples(index=False, name=None), start=1):
        if row_num <= max_saved_id:
            continue
        rows_to_process.append((row_num, row))

    if not rows_to_process:
        print("All questions already processed!")
        return results, csv_file

    # Reordering buffer
    pending_results = {}
    next_expected_id = max_saved_id + 1
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Submit all tasks
        future_to_row = {executor.submit(process_row, item): item[0] for item in rows_to_process}
        
        try:
            for future in concurrent.futures.as_completed(future_to_row):
                row_id = future_to_row[future]
                try:
                    result = future.result()
                    if result:
                        # Buffer the result
                        pending_results[result['ID']] = result
                    else:
                        # Failed/Empty result
                        print(f"⚠ (Failed) - ID={row_id} treating as empty to maintain sequence")
                        pending_results[row_id] = {"ID": row_id, "ANSWER": ""}
                except Exception as e:
                    print(f"✗ Exception for ID {row_id}: {e}")
                    # Treat validation exceptions as empty too to avoid stall
                    pending_results[row_id] = {"ID": row_id, "ANSWER": ""}

                # Process buffer: write all available sequential IDs
                while next_expected_id in pending_results:
                     res = pending_results.pop(next_expected_id)
                     
                     answer = res.get("ANSWER", "")
                     if answer and validate_response(answer):
                        df_row = pd.DataFrame([res])
                        header = not csv_file.exists()
                        mode = 'w' if header else 'a'
                        df_row.to_csv(csv_file, index=False, mode=mode, header=header, encoding='utf-8-sig')
                        print(f"✓ ({len(answer)} chars) saved ID={res['ID']}")
                     else:
                        print(f"⚠ (Skipped/Invalid) - ID={res['ID']} not saved")
                     
                     next_expected_id += 1
                     
        except KeyboardInterrupt:
            print(f"\n\n⚠ Interrupted! Clearing {len(pending_results)} items from buffer...")
            pending_results.clear()
            executor.shutdown(wait=False)
            raise

    print("=" * 80)
    return results, csv_file

# Save results to CSV
def save_to_csv(results, output_path):
    """Save results to CSV with ID and ANSWER columns"""
    
    # Validate results before saving
    print("\n" + "=" * 80)
    print("VALIDATING RESULTS...")
    print("=" * 80)
    
    valid_results = []
    invalid_count = 0
    
    for result in results:
        if result['ANSWER'] and len(result['ANSWER'].strip()) > 0:
            valid_results.append(result)
        else:
            invalid_count += 1
            print(f"✗ ID {result['ID']}: Empty/Invalid answer - Skipping")
    
    print(f"✓ Valid records: {len(valid_results)}")
    print(f"✗ Invalid records: {invalid_count}")
    
    if len(valid_results) == 0:
        print("\n✗ No valid records to save!")
        return None
    
    # Create DataFrame from valid results
    df_results = pd.DataFrame(valid_results)
    
    # Ensure columns are in order: ID, ANSWER
    df_results = df_results[['ID', 'ANSWER']]
    
    # Save to CSV with UTF-8 BOM for Excel compatibility
    csv_file = output_path / f"answers_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    try:
        # Use utf-8-sig (UTF-8 with BOM) for Excel compatibility with Hindi/Unicode text
        df_results.to_csv(csv_file, index=False, encoding='utf-8-sig')
        print(f"\n✓ CSV saved: {csv_file.name}")
        print(f"✓ Total valid records saved: {len(valid_results)}")
        return csv_file
    
    except Exception as e:
        print(f"\n✗ Error saving CSV: {e}")
        return None

# Main function
def main():
    print("=" * 80)
    print("SIMPLE Q&A PROCESSOR - Questions to CSV Answers")
    print("=" * 80)
    
    # Load parquet file
    parquet_path = r"C:\Users\Lenovo\Downloads\train-00000-of-00001.parquet"
    
    df = load_parquet_data(parquet_path)
    if df is None:
        return

    # Process all questions and save answers incrementally
    output_dir = r"C:\Users\Lenovo\OneDrive\Desktop\LLM"
    
    try:
        results, csv_file = process_questions(df, max_questions=500, output_dir=output_dir)
        print(f"\nAnswers incrementally saved to: {csv_file}")
    except KeyboardInterrupt:
        print("\n\n! Process interrupted by user.")
        print(f"Partial results saved to: {output_dir}")
        # Note: process_questions handles its own cleanup, but we catch it here to prevent ugly traceback
        
    print("=" * 80)
    print("✓ COMPLETE!")
    print("=" * 80)

if __name__ == "__main__":
    main()
