import json
import sys

try:
    with open('data/aiva_faqs_extended.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    total_entries = sum(len(section) for section in data.values() if isinstance(section, list))
    print(f'JSON is valid! Total FAQ entries: {total_entries}')
    
except json.JSONDecodeError as e:
    print(f'JSON Error: {e}')
    print(f'Error at line {e.lineno}, column {e.colno}')
    sys.exit(1)
except Exception as e:
    print(f'Other error: {e}')
    sys.exit(1)