# Dataset Import Report

> **Status:** Pending official dataset (`twiggy_genie_v1.zip`).

The workspace `d:\Online_food\` did not contain `twiggy_genie_v1.zip` during initial scaffolding. Per the strict dataset integrity rules, **no replacement or fabricated restaurant/dish data was created**.

## How to Import the Official Dataset

1. Place `twiggy_genie_v1.zip` in `d:\Online_food\twiggy_genie_v1.zip` (or extract it into `d:\Online_food\data\original\`).
2. Run:
   ```powershell
   python backend/app/seed/import_dataset.py
   python backend/app/seed/validate_dataset.py
   ```
3. Inspect the generated `backend/app/seed/import_report.json` to confirm:
   - 120 restaurants imported
   - 3,000 dishes imported
   - 6 cities
   - 40 original intents available in `data/original/intents.json`
   - 0 duplicate IDs and 0 invalid restaurant references
