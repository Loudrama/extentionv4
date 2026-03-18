#!/usr/bin/env python3
"""
Extension Sync Workflow
Copies generated cards.json into the extension bundle
"""

import shutil
from pathlib import Path

def sync_extension():
    """Copy web/cards.json to extension/data/cards.json"""
    
    project_root = Path(__file__).parent
    
    source = project_root / "web" / "cards.json"
    dest = project_root / "extension" / "data" / "cards.json"
    
    # Ensure destination directory exists
    dest.parent.mkdir(parents=True, exist_ok=True)
    
    if not source.exists():
        print(f"❌ Source file not found: {source}")
        print("   Run: python extension_workflow.py --sample")
        return False
    
    try:
        shutil.copy2(source, dest)
        print(f"✅ Synced cards.json to extension")
        print(f"   Source: {source}")
        print(f"   Dest:   {dest}")
        return True
    except Exception as e:
        print(f"❌ Failed to sync: {e}")
        return False

if __name__ == "__main__":
    sync_extension()
