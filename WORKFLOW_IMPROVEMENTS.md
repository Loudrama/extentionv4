# ✅ Workflow Improvements Applied

## What Changed

### 1. **extension_workflow.py** — Hardened for active development

✅ **Auto-create folders**: `outputs/` and `web/` created automatically on first run (no failures on fresh clone)

✅ **Use `sys.executable`**: Correctly detects Python from active venv/environment (works on Windows/macOS/Linux)

✅ **No `shell=True`**: Uses list-based subprocess calls (safer, handles paths with spaces correctly)

✅ **Explicit mode selection**: Must choose `--sample` OR `--custom <path>` (no silent defaults)

✅ **Input validation**: Checks that CSV file exists before running engine (friendly error messages)

✅ **Correct path handling**: Uses `pathlib.Path` for cross-platform compatibility

### 2. **export_for_extension.py** — Flexible Output

✅ **Accepts `--out` parameter**: 
```bash
python export_for_extension.py outputs/decision_output.json --out web/cards.json
```

✅ **Auto-creates output directory**: Parent folders created if they don't exist

✅ **Positional argument**: Input file is first argument (cleaner CLI)

---

## Before → After

### Before (Fragile)
```bash
# Silent default to sample data (confusing)
python extension_workflow.py  # runs on sample without telling you

# Uses shell=True (breaks with spaces in paths)
cmd = f'python engine.py --input {input_file}'

# Assumes folders exist
# export_for_extension.py hardcodes web/cards.json
```

### After (Robust)
```bash
# Must be explicit
python extension_workflow.py --sample          # ✓ Clear
python extension_workflow.py --custom my.csv   # ✓ Clear

# No shell=True (subprocess list call)
engine_cmd = [py, str(ENGINE), "--input", str(input_file)]

# Folders auto-created
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

# Flexible output path
python export_for_extension.py input.json --out custom/path.json
```

---

## Usage Examples

### Quick Start (One-Command)
```bash
python extension_workflow.py --sample
# ✓ Creates outputs/ + web/ automatically
# ✓ Runs engine on data/weekly_reports_sample.csv
# ✓ Exports to web/cards.json
# ✓ Shows summary
```

### With Explanations
```bash
python extension_workflow.py --sample --explain
```

### Custom Data
```bash
python extension_workflow.py --custom data/my_weekly_reports.csv
```

### Custom Output Path
```bash
python extension_workflow.py --sample
python export_for_extension.py outputs/decision_output.json --out my_extension/data.json
```

---

## Error Handling

Now you get friendly errors:

```
# Missing input mode
$ python extension_workflow.py
Error: choose an input mode: --sample OR --custom <path>

# Missing CSV file
$ python extension_workflow.py --custom nonexistent.csv
Error: input CSV not found: /path/to/nonexistent.csv

# Help text
$ python extension_workflow.py --help
```

---

## Cross-Platform Compatibility

✅ **Windows**: Uses `sys.executable` to find correct Python from venv  
✅ **macOS/Linux**: Path handling via `pathlib.Path` (no hardcoded slashes)  
✅ **All OS**: No `shell=True` means spaces in paths work correctly

---

## Ready for Production

The workflow is now:
- ✅ **Safe**: No shell injection, proper path handling
- ✅ **Robust**: Auto-creates folders, validates input
- ✅ **Clear**: Explicit mode selection, no silent defaults
- ✅ **Cross-platform**: Works on Windows/macOS/Linux
- ✅ **Flexible**: Custom output paths supported

**One command to rule them all:**
```bash
python extension_workflow.py --sample
```

Done! 🚀
