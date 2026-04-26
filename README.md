# Industrial IoT Cyber Threat Intelligence Platform

Professional M.Tech project application built with a Flask backend and a React frontend. The platform supports:

- admin and client login
- manual and CSV-based threat prediction
- model accuracy comparison
- prediction history
- project contact and feedback capture
- bottom-right support chatbot

## Default Admin Access

- Username: `sudarshan`
- Email: `udupasudarshan359@gmail.com`
- Password: `admin123`

## Tech Stack

- Backend: Flask, SQLite, scikit-learn
- Frontend: React + Vite
- Models: Random Forest, Decision Tree, Extra Trees, SVM, KNN, Deep Neural Network

## Project Structure

```text
CyberThreatIntelligence/
|-- backend/
|   |-- app.py
|   |-- train_models.py
|   |-- requirements.txt
|   |-- database.db
|   |-- models/
|   `-- uploads/
|-- frontend/
|   |-- src/
|   |-- package.json
|   |-- vite.config.js
|   `-- dist/
`-- README.md
```

## Run in VS Code Terminal

Terminal 1:

```powershell
cd "c:\Users\Sudarshan\Desktop\Self Learner\CyberThreatIntelligence"
venv\Scripts\activate
cd backend
pip install -r requirements.txt
python train_models.py
python app.py
```

Terminal 2:

```powershell
cd "c:\Users\Sudarshan\Desktop\Self Learner\CyberThreatIntelligence"
cd frontend
npm install
npm run dev
```

Development URLs:

```text
Backend API: http://127.0.0.1:5000
Frontend UI: http://127.0.0.1:5173
```

## Notes

- During development, Vite proxies `/api` requests to the Flask backend.
- The Flask app can also serve the built React frontend from `frontend/dist`.
- Clients can register their own accounts from the login page.
- Feedback messages are saved in the local SQLite database.
- A sample CSV template is available from the prediction page.
