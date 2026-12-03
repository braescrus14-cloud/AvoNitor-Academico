"""Modelos candidatos del riego y conjuntos de features (sección `training` de `irrigation.yaml`).

- `decision_tree` y `random_forest`: los que pide el FDC.
- `logistic_regression`: referencia lineal; si un árbol no le gana, el problema era lineal.
- `gradient_boosting`: `HistGradientBoostingClassifier` de scikit-learn, el mismo algoritmo de
  LightGBM (árboles por histogramas que corrigen los errores de los anteriores), sin dependencias
  nuevas y con soporte nativo de datos faltantes.

Los árboles de scikit-learn ≥ 1.4 también aceptan `NaN`; la regresión logística imputa la mediana
y agrega un indicador de dato faltante.

El Random Forest no tiene `n_jobs` propio: se entrena dentro de los procesos de `GridSearchCV` y
`cross_val_predict`, que ya usan `training.n_jobs`, y uno anidado multiplicaría los hilos
(`n_jobs` procesos con `n_jobs` hilos cada uno).
"""

from typing import Any

import pandas as pd
from sklearn.base import ClassifierMixin
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

LOGISTIC_MAX_ITER = 2000
BOOSTING_MAX_ITER = 500
SOIL_TEXTURE_COLUMN = "soil_texture"


def build_candidate(name: str, seed: int) -> tuple[ClassifierMixin, str]:
    """Devuelve el estimador `name` y el prefijo de sus hiperparámetros en la búsqueda."""
    if name == "logistic_regression":
        pipeline = Pipeline(
            [
                ("impute", SimpleImputer(strategy="median", add_indicator=True)),
                ("scale", StandardScaler()),
                ("model", LogisticRegression(max_iter=LOGISTIC_MAX_ITER)),
            ]
        )
        return pipeline, "model__"
    if name == "decision_tree":
        return DecisionTreeClassifier(random_state=seed), ""
    if name == "random_forest":
        return RandomForestClassifier(random_state=seed), ""
    if name == "gradient_boosting":
        return (
            HistGradientBoostingClassifier(
                max_iter=BOOSTING_MAX_ITER, early_stopping=True, random_state=seed
            ),
            "",
        )
    raise ValueError(f"Modelo desconocido: {name!r}")


def parameter_grid(name: str, training: dict[str, Any], prefix: str) -> dict[str, list]:
    """Rejilla de hiperparámetros del candidato, con el prefijo del pipeline."""
    return {f"{prefix}{key}": list(values) for key, values in training["candidates"][name].items()}


def feature_columns(feature_set: str, config: dict[str, Any]) -> list[str]:
    """Columnas del conjunto `feature_set` (`base`, `temporal` o `context`)."""
    training = config["training"]
    columns: list[str] = []
    for part in training["feature_sets"][feature_set]:
        if part == SOIL_TEXTURE_COLUMN:
            columns += [f"soil_{texture}" for texture in training["soil_textures"]]
        else:
            columns += config[part]
    return columns


def add_context_columns(dataset: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    """Agrega la textura del suelo en columnas 0/1 (`soil_<textura>`) para el conjunto `context`."""
    textures = config["training"]["soil_textures"]
    extra = {
        f"soil_{texture}": (dataset[SOIL_TEXTURE_COLUMN] == texture).astype(int)
        for texture in textures
    }
    return dataset.assign(**extra)
