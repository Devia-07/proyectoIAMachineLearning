import ast
from collections import Counter

import pandas as pd

COLS_NUTRICION = ["calorias", "grasa_total", "azucar", "sodio",
                  "proteina", "grasa_saturada", "carbohidratos"]
COLS_PDV = COLS_NUTRICION[1:]  # en % del valor diario (PDV)

# Umbrales de limpieza
MINUTOS_MIN  = 1
MINUTOS_MAX  = 7 * 24 * 60     # 7 días
CALORIAS_MAX = 5000
PDV_MAX      = 1000


def cargar_crudo(ruta_recetas):
    """Lee RAW_recipes.csv, parsea listas y separa nutrition en 7 columnas."""
    columnas = ["name", "id", "minutes", "tags", "nutrition",
                "n_steps", "ingredients", "n_ingredients"]
    df = pd.read_csv(ruta_recetas, usecols=columnas).drop_duplicates(subset="id")

    for col in ["tags", "ingredients", "nutrition"]:
        df[col] = df[col].apply(ast.literal_eval)

    nutricion = pd.DataFrame(df["nutrition"].tolist(), columns=COLS_NUTRICION, index=df.index)
    return pd.concat([df.drop(columns="nutrition"), nutricion], axis=1)


def filtrar_extremos(df):
    """Elimina recetas fuera de umbrales y devuelve (df_limpio, resumen)."""
    incumplen = {
        f"minutes fuera de [{MINUTOS_MIN}, {MINUTOS_MAX}]":
            ~df["minutes"].between(MINUTOS_MIN, MINUTOS_MAX),
        f"calorias fuera de (0, {CALORIAS_MAX}]":
            ~(df["calorias"].gt(0) & df["calorias"].le(CALORIAS_MAX)),
        f"algún nutriente > {PDV_MAX} % del valor diario":
            df[COLS_PDV].gt(PDV_MAX).any(axis=1),
        "n_steps < 1 o n_ingredients < 1":
            (df["n_steps"] < 1) | (df["n_ingredients"] < 1),
    }
    resumen = pd.Series({regla: int(mascara.sum()) for regla, mascara in incumplen.items()},
                        name="recetas_que_incumplen")
    incumple_alguna = pd.concat(incumplen.values(), axis=1).any(axis=1)
    return df[~incumple_alguna].reset_index(drop=True), resumen


def normalizar_ingrediente(texto):
    return " ".join(texto.lower().split())


def normalizar_ingredientes(df):
    df = df.copy()
    df["ingredients"] = df["ingredients"].apply(lambda lista: [normalizar_ingrediente(i) for i in lista])
    return df


def contar_ingredientes(df):
    """Cuenta en cuántas recetas distintas aparece cada ingrediente."""
    return Counter(ing for lista in df["ingredients"] for ing in set(lista))


def agregar_ratings(df, ruta_interacciones):
    """Agrega rating_promedio y n_resenas excluyendo rating == 0 (sin calificar)."""
    inter = pd.read_csv(ruta_interacciones, usecols=["recipe_id", "rating"])
    inter = inter[inter["rating"] > 0]

    por_receta = (inter.groupby("recipe_id")["rating"]
                       .agg(rating_promedio="mean", n_resenas="count")
                       .reset_index()
                       .rename(columns={"recipe_id": "id"}))

    df = df.merge(por_receta, on="id", how="left")
    df["n_resenas"] = df["n_resenas"].fillna(0).astype(int)
    return df


def cargar_y_limpiar(ruta_recetas="data/RAW_recipes.csv",
                     ruta_interacciones="data/RAW_interactions.csv",
                     n_muestra=None, semilla=42):
    """Pipeline completo de limpieza; opcionalmente toma una muestra reproducible."""
    df = cargar_crudo(ruta_recetas)
    df, _ = filtrar_extremos(df)
    df = normalizar_ingredientes(df)
    df = agregar_ratings(df, ruta_interacciones)
    if n_muestra is not None and n_muestra < len(df):
        df = df.sample(n=n_muestra, random_state=semilla).reset_index(drop=True)
    return df
