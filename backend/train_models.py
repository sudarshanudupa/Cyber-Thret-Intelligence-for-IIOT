import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier


BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
MODEL_DIR.mkdir(exist_ok=True)

FEATURE_COLUMNS = [
    "flow_duration",
    "total_fwd_packets",
    "total_backward_packets",
    "fwd_packet_length_mean",
    "bwd_packet_length_mean",
    "packet_rate",
    "protocol_type_enc",
]

np.random.seed(42)
samples_per_class = 2000


def clipped_normal(mean, std, size, min_value=0):
    values = np.random.normal(mean, std, size)
    return np.clip(values, min_value, None)


def build_class_frame(label, config):
    frame = pd.DataFrame(
        {
            "flow_duration": clipped_normal(config["flow_duration"][0], config["flow_duration"][1], samples_per_class),
            "total_fwd_packets": clipped_normal(config["total_fwd_packets"][0], config["total_fwd_packets"][1], samples_per_class).round(),
            "total_backward_packets": clipped_normal(
                config["total_backward_packets"][0], config["total_backward_packets"][1], samples_per_class
            ).round(),
            "fwd_packet_length_mean": clipped_normal(
                config["fwd_packet_length_mean"][0], config["fwd_packet_length_mean"][1], samples_per_class
            ),
            "bwd_packet_length_mean": clipped_normal(
                config["bwd_packet_length_mean"][0], config["bwd_packet_length_mean"][1], samples_per_class
            ),
            "packet_rate": clipped_normal(config["packet_rate"][0], config["packet_rate"][1], samples_per_class),
            "protocol_type_enc": np.full(samples_per_class, config["protocol"]),
            "label": label,
        }
    )
    return frame


class_profiles = {
    "Benign": {
        "flow_duration": (210, 70),
        "total_fwd_packets": (18, 6),
        "total_backward_packets": (14, 5),
        "fwd_packet_length_mean": (78, 18),
        "bwd_packet_length_mean": (58, 16),
        "packet_rate": (46, 14),
        "protocol": 0,
    },
    "DDoS_TCP": {
        "flow_duration": (610, 95),
        "total_fwd_packets": (92, 14),
        "total_backward_packets": (18, 7),
        "fwd_packet_length_mean": (108, 18),
        "bwd_packet_length_mean": (66, 14),
        "packet_rate": (228, 30),
        "protocol": 0,
    },
    "DDoS_UDP": {
        "flow_duration": (470, 88),
        "total_fwd_packets": (104, 16),
        "total_backward_packets": (12, 6),
        "fwd_packet_length_mean": (95, 16),
        "bwd_packet_length_mean": (52, 12),
        "packet_rate": (246, 28),
        "protocol": 1,
    },
    "DDoS_ICMP": {
        "flow_duration": (560, 90),
        "total_fwd_packets": (44, 11),
        "total_backward_packets": (72, 13),
        "fwd_packet_length_mean": (88, 18),
        "bwd_packet_length_mean": (84, 17),
        "packet_rate": (190, 26),
        "protocol": 0,
    },
    "Ransomware": {
        "flow_duration": (720, 110),
        "total_fwd_packets": (62, 12),
        "total_backward_packets": (36, 10),
        "fwd_packet_length_mean": (238, 26),
        "bwd_packet_length_mean": (182, 22),
        "packet_rate": (138, 24),
        "protocol": 0,
    },
    "VulnerabilityScanner": {
        "flow_duration": (165, 48),
        "total_fwd_packets": (24, 8),
        "total_backward_packets": (10, 5),
        "fwd_packet_length_mean": (42, 11),
        "bwd_packet_length_mean": (34, 10),
        "packet_rate": (28, 9),
        "protocol": 1,
    },
}

dataset = pd.concat(
    [build_class_frame(label, profile) for label, profile in class_profiles.items()],
    ignore_index=True,
).sample(frac=1, random_state=42).reset_index(drop=True)

label_encoder = LabelEncoder()
dataset["label_enc"] = label_encoder.fit_transform(dataset["label"])
joblib.dump(label_encoder, MODEL_DIR / "label_encoder.pkl")

scaler = StandardScaler()
X = dataset[FEATURE_COLUMNS]
X_scaled = pd.DataFrame(scaler.fit_transform(X), columns=FEATURE_COLUMNS)
joblib.dump(scaler, MODEL_DIR / "scaler.pkl")
y = dataset["label_enc"]

X_train, X_test, y_train, y_test = train_test_split(
    X_scaled,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y,
)

models = {
    "Random Forest": RandomForestClassifier(n_estimators=180, random_state=42),
    "Decision Tree": DecisionTreeClassifier(random_state=42, max_depth=14),
    "Extra Trees": ExtraTreesClassifier(n_estimators=200, random_state=42),
    "SVM": SVC(kernel="rbf", probability=True, random_state=42),
    "KNN": KNeighborsClassifier(n_neighbors=7),
    "Deep Neural Network": MLPClassifier(hidden_layer_sizes=(128, 96, 48), max_iter=500, random_state=42),
}

filename_map = {
    "Random Forest": "random_forest.pkl",
    "Decision Tree": "decision_tree.pkl",
    "Extra Trees": "extra_trees.pkl",
    "SVM": "svm.pkl",
    "KNN": "knn.pkl",
    "Deep Neural Network": "deep_neural_network.pkl",
}

metrics = {
    "generated_at": pd.Timestamp.utcnow().isoformat(),
    "feature_columns": FEATURE_COLUMNS,
    "classes": label_encoder.classes_.tolist(),
    "models": {},
}

for model_name, model in models.items():
    print(f"Training {model_name}...")
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    metrics["models"][model_name] = {
        "filename": filename_map[model_name],
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(precision_score(y_test, predictions, average="weighted", zero_division=0)),
        "recall": float(recall_score(y_test, predictions, average="weighted", zero_division=0)),
        "f1_score": float(f1_score(y_test, predictions, average="weighted", zero_division=0)),
    }
    joblib.dump(model, MODEL_DIR / filename_map[model_name])
    print(f"Saved {filename_map[model_name]}")

with (MODEL_DIR / "model_metrics.json").open("w", encoding="utf-8") as metrics_file:
    json.dump(metrics, metrics_file, indent=2)

dataset[FEATURE_COLUMNS].sample(24, random_state=42).to_csv(BASE_DIR / "sample_input_template.csv", index=False)

print("\nTraining complete. Models, scaler, metrics, and sample input template were generated.")
