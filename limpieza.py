"""Limpieza de datos del proyecto ¿Qué hay en la olla?

Uso (Personas B y C):
    from limpieza import cargar_y_limpiar
    df = cargar_y_limpiar()
"""

# =====================================================================
#  LIMPIEZA DE DATOS  (este mismo código está en limpieza.py para B y C)
# =====================================================================
import ast
from collections import Counter

import pandas as pd

# Las 7 columnas de "nutrition", en el orden en que vienen en el dataset
COLS_NUTRICION = ["calorias", "grasa_total", "azucar", "sodio",
                  "proteina", "grasa_saturada", "carbohidratos"]
COLS_PDV = COLS_NUTRICION[1:]      # todas menos calorías vienen en % del valor diario (PDV)

# Umbrales de limpieza (la justificación está en el notebook, sección 0.2)
MINUTOS_MIN  = 1                   # 0 min = tiempo no registrado
MINUTOS_MAX  = 7 * 24 * 60         # 10.080 min = 7 días (adobos, curados, fermentaciones)
CALORIAS_MAX = 5000                # calorías por porción
PDV_MAX      = 1000                # 10 veces el valor diario de un nutriente


def cargar_crudo(ruta_recetas):
    """Paso 1: lee RAW_recipes.csv, convierte los textos-lista en listas reales
    y separa 'nutrition' en 7 columnas numéricas."""
    columnas = ["name", "id", "minutes", "tags", "nutrition",
                "n_steps", "ingredients", "n_ingredients"]
    df = pd.read_csv(ruta_recetas, usecols=columnas).drop_duplicates(subset="id")

    for col in ["tags", "ingredients", "nutrition"]:
        df[col] = df[col].apply(ast.literal_eval)        # "['a', 'b']"  ->  ['a', 'b']

    nutricion = pd.DataFrame(df["nutrition"].tolist(), columns=COLS_NUTRICION, index=df.index)
    return pd.concat([df.drop(columns="nutrition"), nutricion], axis=1)


def filtrar_extremos(df):
    """Paso 2: elimina recetas con valores imposibles o extremos.
    Devuelve (df_limpio, tabla con cuántas recetas incumplen cada regla)."""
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
    """'  Olive   OIL ' -> 'olive oil'  (minúsculas y espacios, nada más)."""
    return " ".join(texto.lower().split())


def normalizar_ingredientes(df):
    """Paso 3: aplica normalizar_ingrediente a cada ingrediente de cada receta."""
    df = df.copy()
    df["ingredients"] = df["ingredients"].apply(lambda lista: [normalizar_ingrediente(i) for i in lista])
    return df


def contar_ingredientes(df):
    """En cuántas recetas aparece cada ingrediente (se cuenta una vez por receta)."""
    return Counter(ing for lista in df["ingredients"] for ing in set(lista))


def agregar_ratings(df, ruta_interacciones):
    """Paso 4: agrega rating_promedio y n_resenas por receta, SIN contar los ratings de 0
    (un 0 significa 'reseña sin calificar', es un dato faltante y no 0 estrellas)."""
    inter = pd.read_csv(ruta_interacciones, usecols=["recipe_id", "rating"])
    inter = inter[inter["rating"] > 0]

    por_receta = (inter.groupby("recipe_id")["rating"]
                       .agg(rating_promedio="mean", n_resenas="count")
                       .reset_index()
                       .rename(columns={"recipe_id": "id"}))

    df = df.merge(por_receta, on="id", how="left")
    df["n_resenas"] = df["n_resenas"].fillna(0).astype(int)   # sin reseñas -> 0 reseñas
    return df                                                  # (rating_promedio queda NaN)


def cargar_y_limpiar(ruta_recetas="data/RAW_recipes.csv",
                     ruta_interacciones="data/RAW_interactions.csv",
                     n_muestra=None, semilla=42):
    """FUNCIÓN PARA B Y C: devuelve el DataFrame limpio listo para modelar.

    Columnas: name, id, minutes, tags (lista), ingredients (lista normalizada),
    n_steps, n_ingredients, calorias, grasa_total, azucar, sodio, proteina,
    grasa_saturada, carbohidratos, rating_promedio, n_resenas.
    n_muestra: None = todas las recetas; o un entero (>= 50.000) para una muestra con semilla fija.
    """
    df = cargar_crudo(ruta_recetas)
    df, _ = filtrar_extremos(df)
    df = normalizar_ingredientes(df)
    df = agregar_ratings(df, ruta_interacciones)
    if n_muestra is not None and n_muestra < len(df):
        df = df.sample(n=n_muestra, random_state=semilla).reset_index(drop=True)
    return df
