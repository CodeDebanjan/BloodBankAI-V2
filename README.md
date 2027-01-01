# BloodBank AI — Multi-Blood-Bank Demo

A beginner-friendly educational prototype built with Python, Streamlit, SQLite and Scikit-learn.

## Features
- Super-admin and blood-bank-admin demo login
- Multiple simulated blood banks with bank-specific data access
- Inventory, batch expiry, donations and blood requests
- 7-day and 30-day demand forecasting with a Random Forest Regressor
- Shortage-risk classification with a Random Forest Classifier
- Cross-bank stock overview and coordination request log
- CSV export

## Important limitations
This project is an academic demonstration, not a clinical or operational blood-bank system.
The included records are synthetic demonstration data, not real hospital records.
Predictions must not be used to make clinical allocation or transfusion decisions.
Real blood handling, compatibility, component selection, expiry, transfer and release must
remain under authorized blood-bank professionals and applicable regulations.
The prototype simplifies inventory at blood-group/component level and does not implement
clinical compatibility logic.

## Run on Windows
1. Install Python 3.10 or newer.
2. Extract the ZIP and open the `BloodBank-AI` folder in VS Code.
3. Open the terminal:

```bash
python -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

For macOS/Linux, activate with `source venv/bin/activate`.

## Demo accounts
- Super Admin: `admin` / `admin123`
- Bank A: `banka` / `bank123`
- Bank B: `bankb` / `bank123`
- Bank C: `bankc` / `bank123`

Change these demo passwords before any deployment. Passwords are hashed in the SQLite database.

## First run
The app automatically creates `database/bloodbank.db`, seeds three demo banks and synthetic
records, and trains the models if model files do not exist.

To reset the demo database, stop Streamlit and delete `database/bloodbank.db`, then restart.
To retrain models, delete the `.pkl` files inside `models/` and restart.

## Model design
- Demand: RandomForestRegressor using calendar, lag and rolling-demand features.
- Shortage risk: RandomForestClassifier trained on simulated historical examples.
- Evaluation: chronological holdout for demand; classification report for shortage.
- Synthetic data is only for demonstrating the workflow. Real validation requires sufficiently
  complete, representative historical records from participating blood banks.

## Project structure
- `app.py`: Streamlit interface
- `database/db.py`: schema, seed data and database operations
- `ml/`: dataset generation, training and prediction
- `utils/auth.py`: login and access helpers

## Preview:
<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 30 PM (2)" src="https://github.com/user-attachments/assets/fc6ce09a-74a3-4248-9254-8a1e558de7eb" />
