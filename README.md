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
<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 30 PM (3)" src="https://github.com/user-attachments/assets/096e479e-e684-4a80-b268-29a1bcae4265" />

<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 30 PM (2)" src="https://github.com/user-attachments/assets/2ffd5bc0-54e3-43ba-907e-2edf374a8c08" />

<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 30 PM (1)" src="https://github.com/user-attachments/assets/efbcb7b7-c6cc-4bca-9aac-85279d4a4177" />

<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 30 PM" src="https://github.com/user-attachments/assets/6a702aa8-6ebe-4b92-89e1-88870b0c0b55" />

<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 29 PM (2)" src="https://github.com/user-attachments/assets/a551801d-effd-4a89-9ff7-9d5506ce0c96" />

<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 29 PM (1)" src="https://github.com/user-attachments/assets/e32f4931-177b-46e4-ad21-7c68dc35c0f2" />

<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 28 PM" src="https://github.com/user-attachments/assets/d626ee5a-cb9c-4e65-9c98-5862191163e0" />

<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 27 PM (2)" src="https://github.com/user-attachments/assets/25b978a1-f4b4-483e-99fb-3027a26855d9" />

<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 27 PM (1)" src="https://github.com/user-attachments/assets/15842bb5-d834-4dac-9590-ea38bdb7b789" />

<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 27 PM" src="https://github.com/user-attachments/assets/83edc7a0-0580-4412-aafb-fc3e2fa31cb1" />

<img width="1600" height="900" alt="WhatsApp Image 2026-11-25 at 10 28 25 PM" src="https://github.com/user-attachments/assets/15b2f4fa-aa24-4e76-9096-fab8cfb207a2" />
