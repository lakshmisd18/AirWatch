
from pathlib import Path
import warnings
import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.dummy import DummyRegressor

warnings.filterwarnings("ignore", category=FutureWarning)

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "processed_data.csv"
MODEL_FILE = ROOT / "models" / "aqi_model.pkl"

TARGET = "Next_Day_AQI"
DATE_COLUMN = "Next_Day_Date"

print("\nAIRWATCH - MACHINE LEARNING MODEL TRAINING")
print("=" * 60)

if not DATA_FILE.exists():
    raise FileNotFoundError(
        f"Processed dataset not found: {DATA_FILE}\n"
        "Run: python src/data_processor.py"
    )

df = pd.read_csv(DATA_FILE)

required = ["City", "AQI", "Month", "Day", "DayOfWeek",
            DATE_COLUMN, TARGET]

missing = [column for column in required if column not in df.columns]
if missing:
    raise ValueError(f"Missing required columns: {missing}")

df[DATE_COLUMN] = pd.to_datetime(df[DATE_COLUMN], errors="coerce")
df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")

df = df.dropna(subset=[DATE_COLUMN, TARGET, "City"])
df = df[df[TARGET].between(0, 500)].copy()
df = df.sort_values(DATE_COLUMN).reset_index(drop=True)

if len(df) < 100:
    raise ValueError("Not enough valid records to train the model.")

# Use only current-day information as input.
excluded_columns = {
    TARGET, DATE_COLUMN, "Date", "Next_Day_Date",
    "AQI_Bucket", "Exclusion_Reason"
}

feature_columns = [
    column for column in df.columns
    if column not in excluded_columns
]

categorical_features = [
    column for column in feature_columns
    if column == "City" or df[column].dtype == "object"
]

numeric_features = [
    column for column in feature_columns
    if column not in categorical_features
]

X = df[feature_columns].copy()
y = df[TARGET].astype(float).copy()
target_dates = df[DATE_COLUMN].copy()

# Split by date, not randomly. Test dates must be later than training dates.
unique_dates = np.sort(target_dates.unique())
split_index = int(len(unique_dates) * 0.80)
split_index = max(1, min(split_index, len(unique_dates) - 1))
cutoff_date = unique_dates[split_index]

train_mask = target_dates < cutoff_date
test_mask = target_dates >= cutoff_date

X_train, X_test = X.loc[train_mask], X.loc[test_mask]
y_train, y_test = y.loc[train_mask], y.loc[test_mask]

if X_train.empty or X_test.empty:
    raise ValueError("Chronological train/test split produced an empty set.")

print("\nDATASET")
print("-" * 60)
print("Total records:", len(df))
print("Cities:", df["City"].nunique())
print("Features:", len(feature_columns))
print("Training records:", len(X_train))
print("Testing records:", len(X_test))
print("Training target dates:",
      target_dates.loc[train_mask].min().date(),
      "to",
      target_dates.loc[train_mask].max().date())
print("Testing target dates:",
      target_dates.loc[test_mask].min().date(),
      "to",
      target_dates.loc[test_mask].max().date())

# Preprocessing is fitted on training data only.
numeric_pipeline = Pipeline(steps=[
    ("imputer", SimpleImputer(strategy="median", keep_empty_features=True))
])

categorical_pipeline = Pipeline(steps=[
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("encoder", OneHotEncoder(handle_unknown="ignore"))
])

preprocessor = ColumnTransformer(transformers=[
    ("numeric", numeric_pipeline, numeric_features),
    ("categorical", categorical_pipeline, categorical_features)
])

models = {
    "Random Forest": RandomForestRegressor(
        n_estimators=200,
        max_depth=20,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    ),
    "Extra Trees": ExtraTreesRegressor(
        n_estimators=200,
        max_depth=20,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
}

results = []
best_model = None
best_name = None
best_mae = float("inf")

# Baseline: predict the average AQI from the training set.
baseline = DummyRegressor(strategy="mean")
baseline.fit(X_train, y_train)
baseline_predictions = baseline.predict(X_test)

baseline_mae = mean_absolute_error(y_test, baseline_predictions)
baseline_rmse = np.sqrt(mean_squared_error(y_test, baseline_predictions))
baseline_r2 = r2_score(y_test, baseline_predictions)

print("\nBASELINE MODEL")
print("-" * 60)
print(f"MAE:  {baseline_mae:.2f}")
print(f"RMSE: {baseline_rmse:.2f}")
print(f"R2:   {baseline_r2:.4f}")

for name, estimator in models.items():
    print(f"\nTraining {name}...")

    pipeline = Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("model", estimator)
    ])

    pipeline.fit(X_train, y_train)
    predictions = pipeline.predict(X_test)
    predictions = np.clip(predictions, 0, 500)

    mae = mean_absolute_error(y_test, predictions)
    rmse = np.sqrt(mean_squared_error(y_test, predictions))
    r2 = r2_score(y_test, predictions)

    results.append({
        "name": name,
        "mae": mae,
        "rmse": rmse,
        "r2": r2
    })

    print(f"{name} results:")
    print(f"MAE:  {mae:.2f}")
    print(f"RMSE: {rmse:.2f}")
    print(f"R2:   {r2:.4f}")

    if mae < best_mae:
        best_mae = mae
        best_model = pipeline
        best_name = name

print("\nMODEL COMPARISON")
print("-" * 60)
print(f"{'Model':<20} {'MAE':>10} {'RMSE':>10} {'R2':>10}")
print("-" * 60)
print(f"{'Mean Baseline':<20} {baseline_mae:>10.2f} "
      f"{baseline_rmse:>10.2f} {baseline_r2:>10.4f}")

for result in results:
    print(f"{result['name']:<20} {result['mae']:>10.2f} "
          f"{result['rmse']:>10.2f} {result['r2']:>10.4f}")

MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)

metadata = {
    "model_name": best_name,
    "feature_columns": feature_columns,
    "target": TARGET,
    "target_definition": (
        "AQI on the following calendar day for the same city"
    ),
    "train_cutoff_date": str(pd.Timestamp(cutoff_date).date()),
    "training_records": int(len(X_train)),
    "testing_records": int(len(X_test)),
    "metrics": {
        result["name"]: {
            "MAE": float(result["mae"]),
            "RMSE": float(result["rmse"]),
            "R2": float(result["r2"])
        }
        for result in results
    },
    "baseline_metrics": {
        "MAE": float(baseline_mae),
        "RMSE": float(baseline_rmse),
        "R2": float(baseline_r2)
    }
}

model_package = {
    "pipeline": best_model,
    "metadata": metadata
}

joblib.dump(model_package, MODEL_FILE)

print("\nBEST MODEL")
print("-" * 60)
print("Selected model:", best_name)
print(f"Best MAE: {best_mae:.2f}")
print("Saved model:", MODEL_FILE)

if best_mae >= baseline_mae:
    print("\nWARNING: The selected model did not beat the mean baseline.")
    print("We should investigate before using it for predictions.")
else:
    print("\nThe selected model improved on the mean baseline.")

print("\nMODEL TRAINING COMPLETED SUCCESSFULLY")
print("Note: Test results measure historical performance,")
print("not guaranteed future prediction accuracy.")
