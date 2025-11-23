import os
import json

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def load_json(path):
    with open(path,"r",encoding="utf8") as f:
        return json.load(f)
def save_json(path, obj):
    with open(path,"w",encoding="utf8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
