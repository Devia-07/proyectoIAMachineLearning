# Resumen Ejecutivo — Parte 3: Recomendador de Ingredientes ("¿Te falta algo?")

**Para:** Equipo de Producto de *Olla Inteligente* (e integración en el Informe Ejecutivo por Persona B)  
**Responsable:** Persona C  

## 1. Respuesta a la pregunta de negocio
Cuando un usuario arma su lista de compras, la app puede sugerirle automáticamente los ingredientes que suelen acompañar lo que ya eligió mediante **reglas de asociación** extraídas de las recetas reales de Food.com. Al ordenar las sugerencias por **lift** (y no solo por frecuencia o confianza), el sistema evita recomendaciones obvias como *"sal"* o *"agua"* y propone ingredientes con afinidad culinaria real (por ejemplo, sugerir *salsa de soya* o *jengibre* cuando el usuario ya tiene *aceite de sésamo* y *ajo*).

## 2. Decisiones clave y justificación técnica
* **Filtro de ingredientes ($\ge$ 100 recetas):** Se descartaron ingredientes rarísimos (cola larga) para reducir ruido y memoria, conservando la gran mayoría de las apariciones reales en recetas.
* **FP-Growth sobre Apriori:** Ambos algoritmos producen exactamente los mismos itemsets frecuentes, pero **FP-Growth** es mucho más rápido en ejecución, lo que permite recalcular reglas periódicamente sin cuellos de botella.
* **Umbrales del recomendador (`soporte_min = 0.005`, `confianza_min = 0.30`):** Equilibran cobertura y especificidad. Además, el uso de **lift** como criterio de ordenamiento filtra reglas engañosas de ingredientes omnipresentes (cuyo *lift* es cercano a 1).
* **Segmentación por cocina (Reto opcional):** Al comparar recetas *italianas* vs. *mexicanas*, aparecen reglas exclusivas de cada gastronomía. **Recomendación de producto:** combinar el clasificador de cocina (Parte 1) con el recomendador (Parte 3) para activar reglas específicas según el tipo de plato que el usuario esté preparando.

## 3. Gráficas clave para incluir en el informe
1. **Histograma logarítmico de frecuencia de ingredientes** (justifica el umbral de 100 recetas).
2. **Gráfica de barras Apriori vs. FP-Growth** (demuestra igualdad de resultados y ventaja en tiempo).
3. **Mapa de calor de número de reglas** según soporte y confianza mínimos (justifica los umbrales elegidos).
4. **Tabla Top 15 reglas por lift** y ejemplos reales de la función `recomendar()` en 4 cocinas.
