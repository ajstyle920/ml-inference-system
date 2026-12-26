"""Train several models, record each one in MLflow, and save the best for the API.

Run from the project folder:  python -m training.train_model
See the results:              mlflow ui --backend-store-uri sqlite:///mlflow.db
"""
import hashlib
import json
import os
from pathlib import Path

import joblib
import mlflow
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    r2_score,
)
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from training.train_utils import (
    DATA_FILE_PATH,
    METADATA_PATH,
    MLFLOW_EXPERIMENT,
    MLFLOW_TRACKING_URI,
    MODEL_DIR,
    MODEL_PATH,
)

SEED = 42


def load_data():
    df = (
        pd.read_csv(DATA_FILE_PATH)
        .drop_duplicates()
        .drop(columns=['name', 'model', 'edition'])
    )
    return df.drop(columns=['selling_price']), df['selling_price']


def split_data(X, Y):
    # Some cars have exactly the same features. Give each set of identical cars one
    # group number and keep the group together, so that no test car is also in training.
    groups = pd.util.hash_pandas_object(X, index=False)
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
    train_rows, test_rows = next(splitter.split(X, Y, groups))
    return (
        X.iloc[train_rows], X.iloc[test_rows],
        Y.iloc[train_rows], Y.iloc[test_rows],
        groups.iloc[train_rows],
    )


def build_pipeline(X, regressor):
    """Preprocessing and model in one object, so training and the API do the same steps."""
    num_cols = X.select_dtypes(include='number').columns.to_list()
    cat_cols = [col for col in X.columns if col not in num_cols]

    num_pipe = Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler()),
    ])
    cat_pipe = Pipeline([
        ('imputer', SimpleImputer(strategy='constant', fill_value='missing')),
        ('encoder', OneHotEncoder(handle_unknown='ignore', sparse_output=False)),
    ])
    preprocessor = ColumnTransformer([
        ('num', num_pipe, num_cols),
        ('cat', cat_pipe, cat_cols),
    ])
    return Pipeline([('pre', preprocessor), ('model', regressor)])


def with_log_price(pipeline):
    """Learn log(price) and convert back, so a predicted price is never negative."""
    return TransformedTargetRegressor(pipeline, func=np.log1p, inverse_func=np.expm1)


def get_candidates(X):
    baseline = RandomForestRegressor(n_estimators=10, max_depth=5, random_state=SEED)
    forest = RandomForestRegressor(
        n_estimators=100, min_samples_leaf=2, random_state=SEED
    )
    boosting = GradientBoostingRegressor(
        n_estimators=300, max_depth=5, learning_rate=0.1, random_state=SEED
    )
    return {
        'baseline_random_forest': build_pipeline(X, baseline),
        'ridge_log_price': with_log_price(build_pipeline(X, Ridge())),
        'random_forest_log_price': with_log_price(build_pipeline(X, forest)),
        'gradient_boosting_log_price': with_log_price(build_pipeline(X, boosting)),
    }


def get_regressor(model):
    pipeline = model.regressor if isinstance(model, TransformedTargetRegressor) else model
    return pipeline.named_steps['model']


def main():
    X, Y = load_data()
    X_train, X_test, Y_train, Y_test, train_groups = split_data(X, Y)

    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(MLFLOW_EXPERIMENT)

    results = {}
    for name, model in get_candidates(X_train).items():
        with mlflow.start_run(run_name=name) as run:
            # 5-fold cross-validation on training data. This score picks the winner.
            cv_mae = -cross_val_score(
                model, X_train, Y_train, groups=train_groups,
                cv=GroupKFold(n_splits=5), scoring='neg_mean_absolute_error',
            ).mean()

            # The test set is only for reporting, never for choosing the model.
            model.fit(X_train, Y_train)
            predictions = model.predict(X_test)
            metrics = {
                'cv_mae': cv_mae,
                'test_mae': mean_absolute_error(Y_test, predictions),
                'test_mape': mean_absolute_percentage_error(Y_test, predictions),
                'test_r2': r2_score(Y_test, predictions),
            }

            mlflow.log_params(get_regressor(model).get_params())
            mlflow.log_metrics(metrics)
            results[name] = {'model': model, 'run_id': run.info.run_id, 'metrics': metrics}

        print(
            f"{name:30} cv_mae={metrics['cv_mae']:>9,.0f}  "
            f"test_mae={metrics['test_mae']:>9,.0f}  "
            f"test_mape={metrics['test_mape']:.1%}  test_r2={metrics['test_r2']:.3f}"
        )

    best_name = min(results, key=lambda name: results[name]['metrics']['cv_mae'])
    best = results[best_name]

    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(best['model'], MODEL_PATH, compress=3)
    # Same fingerprint that the API calculates and returns as model_version.
    model_version = hashlib.sha256(Path(MODEL_PATH).read_bytes()).hexdigest()[:12]

    metadata = {
        'model_version': model_version,
        'model_name': best_name,
        'mlflow_run_id': best['run_id'],
        'scikit_learn_version': sklearn.__version__,
        'metrics': {key: round(value, 4) for key, value in best['metrics'].items()},
    }
    Path(METADATA_PATH).write_text(json.dumps(metadata, indent=2) + '\n')

    # Keep the exact model file and its version inside the winning MLflow run.
    with mlflow.start_run(run_id=best['run_id']):
        mlflow.set_tags({'model_version': model_version, 'selected_for_api': 'true'})
        mlflow.log_artifact(MODEL_PATH, artifact_path='model')
        mlflow.log_artifact(METADATA_PATH, artifact_path='model')

    print(f'\nSaved {best_name} as version {model_version}')


if __name__ == '__main__':
    main()
