# ⚡ Quick Start: Chrome Extension in 5 Minutes

## 1️⃣ Generate Seller Data
```bash
python extension_workflow.py --sample
```
✅ Creates: `web/cards.json`

## 2️⃣ Copy to Extension
```bash
python sync_extension.py
```
✅ Creates: `extension/data/cards.json`

## 3️⃣ Load in Chrome
1. Go to `chrome://extensions/`
2. Turn on **Developer mode** (top right)
3. Click **Load unpacked**
4. Select `extension/` folder
5. Done! Click the icon ✨

## 4️⃣ Test It
- See 3 sellers (S001, S002, S003)
- Search by seller ID
- Click any seller for details
- View KPIs, drivers, actions

## 5️⃣ Customize
Edit these files:
- **Colors**: `extension/css/popup.css`
- **Layout**: `extension/popup.html`
- **Features**: `extension/js/popup.js`

---

## What You Have

✅ **3-seller sample data** (color-coded decisions)
✅ **Fully functional popup** (search + details)
✅ **Professional styling** (responsive, accessible)
✅ **One-command sync** (keep data in sync)

---

## Next Steps

1. **Customize colors** → Edit `popup.css`
2. **Add filters** → Edit `popup.js`
3. **Use your data** → Run with `--custom path/to/csv`
4. **Deploy** → Package `.crx` or move to API

---

See [EXTENSION_WORKFLOW.md](EXTENSION_WORKFLOW.md) for detailed guide.
