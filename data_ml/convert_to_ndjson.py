import os
import json

def convert_to_ndjson(folder_path):
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith('.json'):
                json_path = os.path.join(root, file)
                ndjson_path = os.path.join(root, file.replace('.json', '.jsonl'))
                
                # Skip if the target file already exists
                if os.path.exists(ndjson_path):
                    continue
                
                try:
                    with open(json_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    if isinstance(data, list):
                        with open(ndjson_path, 'w', encoding='utf-8') as f:
                            for item in data:
                                f.write(json.dumps(item, ensure_ascii=False) + '\n')
                        print(f"Converted {json_path} to {ndjson_path}")
                    else:
                        print(f"Skipped {json_path} (not a JSON array)")
                except Exception as e:
                    print(f"Error processing {json_path}: {e}")

if __name__ == "__main__":
    base_path = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_path, 'data')
    convert_to_ndjson(data_path)
