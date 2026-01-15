import csv
import re
import os

input_file = 'answers_20260114_115230.csv'
output_file = 'answers_cleaned.csv'

def clean_text(text):
    if not text:
        return text
    # Remove markdown bold syntax '**'
    text = text.replace('**', '')
    
    # Remove " - " (dash surrounded by spaces), often used as bullet points in this data
    # We want to keep hyphens in words like "Green-farming" (no spaces around hyphen)
    text = text.replace(' - ', ' ')
    
    # Remove ", -" which seems to be another artifact based on the view
    text = text.replace(', -', ',')
    
    # Clean up multiple spaces that might have been created
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def clean_csv():
    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found.")
        return

    with open(input_file, 'r', encoding='utf-8') as f_in, \
         open(output_file, 'w', encoding='utf-8', newline='') as f_out:
        
        reader = csv.DictReader(f_in)
        fieldnames = reader.fieldnames
        
        writer = csv.DictWriter(f_out, fieldnames=fieldnames)
        writer.writeheader()
        
        count = 0
        for row in reader:
            # Clean the 'ANSWER' column primarily, but safe to clean ID if needed (though unlikely to have markdown)
            # Based on file view, 'ANSWER' is the main content.
            if 'ANSWER' in row:
                row['ANSWER'] = clean_text(row['ANSWER'])
            
            writer.writerow(row)
            count += 1
            
    print(f"Successfully cleaned {count} rows. Saved to {output_file}")

if __name__ == "__main__":
    clean_csv()
