import sys
import os
sys.path.append(os.path.dirname(__file__))

from musescore_mcp import get_score_structure, add_text, add_note, export_score

print("--- Testing get_score_structure() ---")
try:
    struct = get_score_structure()
    print(struct)
except Exception as e:
    print(f"Error: {e}")

print("--- Testing add_text() ---")
try:
    res = add_text("MCP Generated Score", "title")
    print(res)
except Exception as e:
    print(f"Error: {e}")

print("--- Testing add_note() ---")
try:
    # 60 = Middle C, 4 = Quarter note
    res = add_note(60, 4, 0)
    print(res)
except Exception as e:
    print(f"Error: {e}")
