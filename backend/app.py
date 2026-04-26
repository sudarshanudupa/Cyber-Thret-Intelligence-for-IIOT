import hashlib
import json
import os
import sqlite3
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import List, Optional

import joblib
import pandas as pd
from flask import Flask, jsonify, request, send_from_directory, session
from werkzeug.utils import secure_filename


BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
DB_PATH = BASE_DIR / "database.db"
MODEL_DIR = BASE_DIR / "models"
UPLOAD_DIR = BASE_DIR / "uploads"
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"

ADMIN_USERNAME = "sudarshan"
ADMIN_FULL_NAME = "Sudarshan Udupa"
ADMIN_EMAIL = "udupasudarshan359@gmail.com"
ADMIN_PASSWORD = "admin123"

FEATURE_METADATA = [
    {
        "key": "flow_duration",
        "label": "Flow Duration",
        "description": "Total duration of the communication flow in milliseconds.",
    },
    {
        "key": "total_fwd_packets",
        "label": "Forward Packets",
        "description": "Packets transmitted from source to destination.",
    },
    {
        "key": "total_backward_packets",
        "label": "Backward Packets",
        "description": "Packets returned from destination to source.",
    },
    {
        "key": "fwd_packet_length_mean",
        "label": "Mean Forward Packet Length",
        "description": "Average payload length of forward packets.",
    },
    {
        "key": "bwd_packet_length_mean",
        "label": "Mean Backward Packet Length",
        "description": "Average payload length of backward packets.",
    },
    {
        "key": "packet_rate",
        "label": "Packet Rate",
        "description": "Average packet frequency observed in the flow.",
    },
    {
        "key": "protocol_type_enc",
        "label": "Protocol",
        "description": "Encoded network protocol where 0=TCP and 1=UDP.",
    },
]
FEATURE_COLUMNS = [item["key"] for item in FEATURE_METADATA]
PROTOCOL_OPTIONS = [
    {"label": "TCP", "value": 0},
    {"label": "UDP", "value": 1},
]
MODEL_FILES = {
    "Random Forest": "random_forest.pkl",
    "Decision Tree": "decision_tree.pkl",
    "Extra Trees": "extra_trees.pkl",
    "SVM": "svm.pkl",
    "KNN": "knn.pkl",
    "Deep Neural Network": "deep_neural_network.pkl",
}

app = Flask(__name__, static_folder=None)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "iiot_mtech_project_2026")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

UPLOAD_DIR.mkdir(exist_ok=True)
MODEL_DIR.mkdir(exist_ok=True)

models = {}
model_metrics = {}
label_encoder = None
scaler = None
best_model_name = "Random Forest"


def hash_password(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def get_db_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def ensure_column(cursor: sqlite3.Cursor, table_name: str, column_name: str, definition: str) -> None:
    cursor.execute(f"PRAGMA table_info({table_name})")
    existing_columns = {row[1] for row in cursor.fetchall()}
    if column_name not in existing_columns:
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}")


def init_db() -> None:
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            full_name TEXT,
            password TEXT,
            email TEXT UNIQUE,
            role TEXT DEFAULT 'client',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            input_type TEXT,
            filename TEXT,
            model_used TEXT,
            prediction_summary TEXT,
            accuracy REAL,
            recommended_model TEXT,
            result_payload TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            message TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    ensure_column(cursor, "users", "full_name", "TEXT")
    ensure_column(cursor, "users", "created_at", "DATETIME")
    ensure_column(cursor, "predictions", "input_type", "TEXT")
    ensure_column(cursor, "predictions", "prediction_summary", "TEXT")
    ensure_column(cursor, "predictions", "accuracy", "REAL")
    ensure_column(cursor, "predictions", "recommended_model", "TEXT")
    ensure_column(cursor, "predictions", "result_payload", "TEXT")

    admin_password_hash = hash_password(ADMIN_PASSWORD)
    cursor.execute(
        "SELECT id FROM users WHERE username = ? OR email = ?",
        (ADMIN_USERNAME, ADMIN_EMAIL),
    )
    existing_admin = cursor.fetchone()
    if existing_admin:
        cursor.execute(
            """
            UPDATE users
            SET username = ?, full_name = ?, password = ?, email = ?, role = 'admin'
            WHERE id = ?
            """,
            (ADMIN_USERNAME, ADMIN_FULL_NAME, admin_password_hash, ADMIN_EMAIL, existing_admin["id"]),
        )
    else:
        cursor.execute(
            """
            INSERT INTO users (username, full_name, password, email, role)
            VALUES (?, ?, ?, ?, 'admin')
            """,
            (ADMIN_USERNAME, ADMIN_FULL_NAME, admin_password_hash, ADMIN_EMAIL),
        )

    connection.commit()
    connection.close()


def load_models() -> None:
    global label_encoder, scaler, best_model_name, models, model_metrics

    models = {}
    model_metrics = {}

    metrics_path = MODEL_DIR / "model_metrics.json"
    if metrics_path.exists():
        with metrics_path.open("r", encoding="utf-8") as metrics_file:
            metadata = json.load(metrics_file)
        for name, details in metadata.get("models", {}).items():
            model_metrics[name] = details

    for model_name, filename in MODEL_FILES.items():
        model_path = MODEL_DIR / filename
        if model_path.exists():
            models[model_name] = joblib.load(model_path)

    scaler_path = MODEL_DIR / "scaler.pkl"
    label_path = MODEL_DIR / "label_encoder.pkl"
    scaler = joblib.load(scaler_path) if scaler_path.exists() else None
    label_encoder = joblib.load(label_path) if label_path.exists() else None

    if model_metrics:
        best_model_name = max(
            model_metrics.items(),
            key=lambda item: item[1].get("accuracy", 0),
        )[0]
    elif models:
        best_model_name = next(iter(models.keys()))


def user_response(record: sqlite3.Row) -> dict:
    return {
        "id": record["id"],
        "username": record["username"],
        "fullName": record["full_name"] or record["username"],
        "email": record["email"],
        "role": record["role"],
        "createdAt": record["created_at"],
    }


def history_response(record: sqlite3.Row) -> dict:
    payload = {}
    if record["result_payload"]:
        try:
            payload = json.loads(record["result_payload"])
        except json.JSONDecodeError:
            payload = {}
    return {
        "id": record["id"],
        "userId": record["user_id"],
        "inputType": record["input_type"],
        "filename": record["filename"],
        "modelUsed": record["model_used"],
        "predictionSummary": safe_json_load(record["prediction_summary"]),
        "accuracy": record["accuracy"],
        "recommendedModel": record["recommended_model"],
        "result": payload,
        "timestamp": record["timestamp"],
    }


def safe_json_load(value):
    if not value:
        return {}
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return {}


def login_required(endpoint):
    @wraps(endpoint)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"ok": False, "message": "Authentication required."}), 401
        return endpoint(*args, **kwargs)

    return wrapper


def admin_required(endpoint):
    @wraps(endpoint)
    @login_required
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            return jsonify({"ok": False, "message": "Admin access required."}), 403
        return endpoint(*args, **kwargs)

    return wrapper


def normalize_model_choice(model_name: Optional[str]) -> str:
    if not model_name:
        return best_model_name
    if model_name.lower().startswith("auto"):
        return best_model_name
    return model_name


def rankings(limit: Optional[int] = None) -> List[dict]:
    ranking_items = []
    for name in models:
        metrics = model_metrics.get(name, {})
        ranking_items.append(
            {
                "name": name,
                "accuracy": round(metrics.get("accuracy", 0) * 100, 2),
                "precision": round(metrics.get("precision", 0) * 100, 2),
                "recall": round(metrics.get("recall", 0) * 100, 2),
                "f1Score": round(metrics.get("f1_score", 0) * 100, 2),
                "isRecommended": name == best_model_name,
            }
        )
    ranking_items.sort(key=lambda item: item["accuracy"], reverse=True)
    return ranking_items[:limit] if limit else ranking_items


def prepare_features(dataframe: pd.DataFrame):
    missing_columns = [column for column in FEATURE_COLUMNS if column not in dataframe.columns]
    if missing_columns:
        raise ValueError(
            "Missing required columns: "
            + ", ".join(missing_columns)
        )

    prepared = dataframe[FEATURE_COLUMNS].copy()
    for column in FEATURE_COLUMNS:
        prepared[column] = pd.to_numeric(prepared[column], errors="coerce")

    if prepared.isna().any().any():
        raise ValueError("Every feature must contain a valid numeric value.")

    prepared["protocol_type_enc"] = prepared["protocol_type_enc"].astype(int)
    scaled_frame = prepared
    if scaler is not None:
        scaled_frame = pd.DataFrame(
            scaler.transform(prepared),
            columns=FEATURE_COLUMNS,
        )
    return prepared, scaled_frame


def decode_predictions(encoded_predictions):
    if label_encoder is not None:
        return label_encoder.inverse_transform(encoded_predictions).tolist()
    return [str(item) for item in encoded_predictions]


def predict_with_model(model_name: str, prepared_scaled: pd.DataFrame) -> dict:
    model = models.get(model_name)
    if model is None:
        raise ValueError(f"Model '{model_name}' is unavailable. Run train_models.py first.")

    encoded_predictions = model.predict(prepared_scaled)
    decoded_predictions = decode_predictions(encoded_predictions)

    confidences = []
    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(prepared_scaled)
        confidences = [round(float(max(probability_row)) * 100, 2) for probability_row in probabilities]

    metrics = model_metrics.get(model_name, {})
    summary = pd.Series(decoded_predictions).value_counts().to_dict()

    return {
        "modelName": model_name,
        "accuracy": round(metrics.get("accuracy", 0) * 100, 2),
        "precision": round(metrics.get("precision", 0) * 100, 2),
        "recall": round(metrics.get("recall", 0) * 100, 2),
        "f1Score": round(metrics.get("f1_score", 0) * 100, 2),
        "predictions": decoded_predictions,
        "confidences": confidences,
        "summary": summary,
        "recommended": model_name == best_model_name,
    }


def compare_models(prepared_scaled: pd.DataFrame) -> list[dict]:
    comparison = []
    for model_name in models:
        prediction = predict_with_model(model_name, prepared_scaled)
        comparison.append(
            {
                "modelName": prediction["modelName"],
                "accuracy": prediction["accuracy"],
                "prediction": prediction["predictions"][0],
                "confidence": prediction["confidences"][0] if prediction["confidences"] else None,
                "recommended": prediction["recommended"],
            }
        )
    comparison.sort(key=lambda item: item["accuracy"], reverse=True)
    return comparison


def save_prediction(
    user_id: int,
    input_type: str,
    filename: Optional[str],
    model_name: str,
    prediction_result: dict,
    comparison_result: Optional[List[dict]] = None,
) -> None:
    payload = {
        "primary": prediction_result,
        "comparison": comparison_result or [],
    }
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute(
        """
        INSERT INTO predictions (
            user_id, input_type, filename, model_used, prediction_summary,
            accuracy, recommended_model, result_payload
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            input_type,
            filename,
            model_name,
            json.dumps(prediction_result.get("summary", {})),
            prediction_result.get("accuracy"),
            best_model_name,
            json.dumps(payload),
        ),
    )
    connection.commit()
    connection.close()


def app_shell_payload():
    classes = []
    if label_encoder is not None:
        classes = label_encoder.classes_.tolist()

    return {
        "project": {
            "title": "Industrial IoT Cyber Threat Intelligence Platform",
            "subtitle": "Professional M.Tech project dashboard for threat detection, model comparison, and guided incident insight.",
            "owner": ADMIN_FULL_NAME,
            "ownerEmail": ADMIN_EMAIL,
            "bestModel": best_model_name,
        },
        "features": FEATURE_METADATA,
        "protocolOptions": PROTOCOL_OPTIONS,
        "modelRankings": rankings(),
        "threatLabels": classes,
    }


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify({"ok": False, "message": "Uploaded file is too large. Please keep it under 16 MB."}), 413


@app.get("/api/health")
def health():
    return jsonify(
        {
            "ok": True,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "modelsLoaded": len(models),
            "bestModel": best_model_name,
        }
    )


@app.get("/api/bootstrap")
def bootstrap():
    return jsonify({"ok": True, "data": app_shell_payload()})


@app.get("/api/session")
def current_session():
    if "user_id" not in session:
        return jsonify({"ok": True, "authenticated": False, "data": app_shell_payload()})

    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],))
    record = cursor.fetchone()
    connection.close()

    if not record:
        session.clear()
        return jsonify({"ok": True, "authenticated": False, "data": app_shell_payload()})

    return jsonify(
        {
            "ok": True,
            "authenticated": True,
            "user": user_response(record),
            "data": app_shell_payload(),
        }
    )


@app.post("/api/login")
def login():
    payload = request.get_json(silent=True) or {}
    identifier = (payload.get("username") or "").strip()
    password = payload.get("password") or ""
    if not identifier or not password:
        return jsonify({"ok": False, "message": "Username/email and password are required."}), 400

    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT * FROM users
        WHERE (username = ? OR email = ?) AND password = ?
        """,
        (identifier, identifier, hash_password(password)),
    )
    record = cursor.fetchone()
    connection.close()

    if not record:
        return jsonify({"ok": False, "message": "Invalid credentials. Please try again."}), 401

    session["user_id"] = record["id"]
    session["username"] = record["username"]
    session["role"] = record["role"]

    return jsonify({"ok": True, "message": "Login successful.", "user": user_response(record)})


@app.post("/api/register")
def register():
    payload = request.get_json(silent=True) or {}
    full_name = (payload.get("fullName") or "").strip()
    username = (payload.get("username") or "").strip().lower()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    if not all([full_name, username, email, password]):
        return jsonify({"ok": False, "message": "Full name, username, email, and password are required."}), 400

    role = "admin" if email == ADMIN_EMAIL else "client"
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO users (username, full_name, password, email, role)
            VALUES (?, ?, ?, ?, ?)
            """,
            (username, full_name, hash_password(password), email, role),
        )
        connection.commit()
    except sqlite3.IntegrityError:
        connection.close()
        return jsonify({"ok": False, "message": "Username or email already exists."}), 409

    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    record = cursor.fetchone()
    connection.close()

    session["user_id"] = record["id"]
    session["username"] = record["username"]
    session["role"] = record["role"]

    return jsonify(
        {
            "ok": True,
            "message": "Account created successfully.",
            "user": user_response(record),
        }
    )


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"ok": True, "message": "Logged out successfully."})


@app.get("/api/models")
def get_models():
    return jsonify(
        {
            "ok": True,
            "models": rankings(),
            "recommendedModel": best_model_name,
            "featureMetadata": FEATURE_METADATA,
            "protocolOptions": PROTOCOL_OPTIONS,
        }
    )


@app.get("/api/dashboard/client")
@login_required
def client_dashboard():
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT * FROM predictions
        WHERE user_id = ?
        ORDER BY timestamp DESC
        LIMIT 6
        """,
        (session["user_id"],),
    )
    recent_predictions = [history_response(row) for row in cursor.fetchall()]
    cursor.execute("SELECT COUNT(*) AS total FROM predictions WHERE user_id = ?", (session["user_id"],))
    total_predictions = cursor.fetchone()["total"]
    cursor.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],))
    user_record = cursor.fetchone()
    connection.close()

    return jsonify(
        {
            "ok": True,
            "user": user_response(user_record),
            "stats": {
                "totalPredictions": total_predictions,
                "availableModels": len(models),
                "recommendedModel": best_model_name,
            },
            "recentPredictions": recent_predictions,
            "modelRankings": rankings(),
            "project": app_shell_payload()["project"],
            "features": FEATURE_METADATA,
        }
    )


@app.get("/api/dashboard/admin")
@admin_required
def admin_dashboard():
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM users ORDER BY created_at DESC")
    users = [user_response(row) for row in cursor.fetchall()]

    cursor.execute(
        """
        SELECT predictions.*, users.username
        FROM predictions
        LEFT JOIN users ON users.id = predictions.user_id
        ORDER BY predictions.timestamp DESC
        LIMIT 12
        """
    )
    recent_predictions = []
    for row in cursor.fetchall():
        entry = history_response(row)
        entry["username"] = row["username"]
        recent_predictions.append(entry)

    cursor.execute("SELECT COUNT(*) AS total FROM users")
    total_users = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM users WHERE role = 'client'")
    total_clients = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM predictions")
    total_predictions = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM feedback")
    total_feedback = cursor.fetchone()["total"]

    cursor.execute("SELECT * FROM feedback ORDER BY created_at DESC LIMIT 8")
    feedback_items = [dict(row) for row in cursor.fetchall()]
    connection.close()

    return jsonify(
        {
            "ok": True,
            "stats": {
                "totalUsers": total_users,
                "totalClients": total_clients,
                "totalPredictions": total_predictions,
                "totalFeedback": total_feedback,
            },
            "users": users,
            "recentPredictions": recent_predictions,
            "feedback": feedback_items,
            "modelRankings": rankings(),
        }
    )


@app.post("/api/predict/manual")
@login_required
def manual_prediction():
    payload = request.get_json(silent=True) or {}
    selected_model = normalize_model_choice(payload.get("model"))
    compare_all_models = bool(payload.get("compareAll"))
    inputs = payload.get("inputs") or {}

    if selected_model not in models:
        return jsonify({"ok": False, "message": "Selected model is not available."}), 400

    try:
        input_frame = pd.DataFrame([[inputs[column] for column in FEATURE_COLUMNS]], columns=FEATURE_COLUMNS)
        prepared_raw, prepared_scaled = prepare_features(input_frame)
    except KeyError:
        return jsonify({"ok": False, "message": "All input features are required."}), 400
    except ValueError as error:
        return jsonify({"ok": False, "message": str(error)}), 400

    primary_result = predict_with_model(selected_model, prepared_scaled)
    comparison = compare_models(prepared_scaled) if compare_all_models else None
    save_prediction(
        user_id=session["user_id"],
        input_type="manual",
        filename=None,
        model_name=selected_model,
        prediction_result=primary_result,
        comparison_result=comparison,
    )

    return jsonify(
        {
            "ok": True,
            "message": "Prediction completed successfully.",
            "inputSnapshot": prepared_raw.iloc[0].to_dict(),
            "result": primary_result,
            "comparison": comparison,
            "recommendedModel": best_model_name,
        }
    )


@app.post("/api/predict/upload")
@login_required
def upload_prediction():
    selected_model = normalize_model_choice(request.form.get("model"))
    uploaded_file = request.files.get("file")
    if selected_model not in models:
        return jsonify({"ok": False, "message": "Selected model is not available."}), 400
    if uploaded_file is None or not uploaded_file.filename:
        return jsonify({"ok": False, "message": "Please choose a CSV file to upload."}), 400
    if not uploaded_file.filename.lower().endswith(".csv"):
        return jsonify({"ok": False, "message": "Only CSV files are supported."}), 400

    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    filename = f"{timestamp}_{secure_filename(uploaded_file.filename)}"
    file_path = UPLOAD_DIR / filename
    uploaded_file.save(file_path)

    try:
        dataframe = pd.read_csv(file_path)
        _prepared_raw, prepared_scaled = prepare_features(dataframe)
    except Exception as error:
        if file_path.exists():
            file_path.unlink()
        return jsonify({"ok": False, "message": str(error)}), 400

    primary_result = predict_with_model(selected_model, prepared_scaled)
    save_prediction(
        user_id=session["user_id"],
        input_type="csv",
        filename=filename,
        model_name=selected_model,
        prediction_result=primary_result,
    )

    sample_rows = []
    for index, threat in enumerate(primary_result["predictions"][:25], start=1):
        confidence = primary_result["confidences"][index - 1] if primary_result["confidences"] else None
        sample_rows.append(
            {
                "row": index,
                "prediction": threat,
                "confidence": confidence,
            }
        )

    return jsonify(
        {
            "ok": True,
            "message": "CSV analysis completed successfully.",
            "filename": filename,
            "totalRows": len(primary_result["predictions"]),
            "result": primary_result,
            "sampleRows": sample_rows,
            "recommendedModel": best_model_name,
        }
    )


@app.get("/api/sample-template")
def sample_template():
    sample_frame = pd.DataFrame(
        [
            [210.0, 18, 12, 72.5, 54.4, 45.0, 0],
            [420.0, 77, 14, 96.2, 61.8, 188.0, 1],
        ],
        columns=FEATURE_COLUMNS,
    )
    sample_path = BASE_DIR / "sample_input_template.csv"
    sample_frame.to_csv(sample_path, index=False)
    return send_from_directory(BASE_DIR, sample_path.name, as_attachment=True)


@app.post("/api/chat")
def chat():
    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or "").strip().lower()
    reply = (
        "I can help with model accuracy, required input fields, threat labels, contact information, "
        "or how to run a prediction."
    )

    if "accuracy" in message or "best model" in message:
        top_models = rankings(limit=3)
        formatted = ", ".join(f"{item['name']} ({item['accuracy']}%)" for item in top_models)
        reply = f"The top-performing models right now are {formatted}. The recommended default model is {best_model_name}."
    elif "feature" in message or "input" in message or "csv" in message:
        columns = ", ".join(FEATURE_COLUMNS)
        reply = f"For manual entry or CSV upload, use these features: {columns}. Protocol uses 0 for TCP and 1 for UDP."
    elif "threat" in message or "detect" in message:
        labels = ", ".join(app_shell_payload()["threatLabels"]) or "Benign, DDoS_TCP, DDoS_UDP, DDoS_ICMP, Ransomware, VulnerabilityScanner"
        reply = f"The platform can classify these traffic outcomes: {labels}."
    elif "contact" in message or "email" in message or "feedback" in message:
        reply = f"You can reach Sudarshan Udupa directly at {ADMIN_EMAIL} for feedback, demo questions, or project discussion."
    elif "login" in message or "admin" in message:
        reply = (
            f"Use username '{ADMIN_USERNAME}' or email '{ADMIN_EMAIL}' for the admin account. "
            f"The default admin password is '{ADMIN_PASSWORD}'."
        )
    elif "hello" in message or "hi" in message:
        reply = "Hello. I’m your IIoT project assistant. Ask me about predictions, models, required fields, or contact details."

    return jsonify({"ok": True, "reply": reply})


@app.get("/api/contact")
def contact_details():
    return jsonify(
        {
            "ok": True,
            "contact": {
                "name": ADMIN_FULL_NAME,
                "email": ADMIN_EMAIL,
                "title": "M.Tech Project Lead",
                "message": "Use the form to share feedback, request access support, or discuss the project.",
            },
        }
    )


@app.post("/api/contact")
def submit_feedback():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or session.get("username") or "Anonymous").strip()
    email = (payload.get("email") or "").strip()
    message = (payload.get("message") or "").strip()

    if not message:
        return jsonify({"ok": False, "message": "Please enter a feedback or query message."}), 400

    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute(
        "INSERT INTO feedback (name, email, message) VALUES (?, ?, ?)",
        (name, email, message),
    )
    connection.commit()
    connection.close()

    return jsonify({"ok": True, "message": "Thanks. Your feedback has been recorded successfully."})


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_frontend(path: str):
    if FRONTEND_DIST.exists():
        requested = FRONTEND_DIST / path
        if path and requested.exists() and requested.is_file():
            return send_from_directory(FRONTEND_DIST, path)
        return send_from_directory(FRONTEND_DIST, "index.html")

    return jsonify(
        {
            "ok": True,
            "message": "Frontend build not found yet. Run the React build inside frontend/ and reload the app.",
        }
    )


init_db()
load_models()


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
