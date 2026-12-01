# Reporte técnico

Coordina **Felipe**. Máximo 6 páginas sin contar la portada ni el apéndice del AI log.
Reparto: unas 1.5 páginas por pilar (Román, Felipe, Gabriel, cada uno con una figura como máximo) y 1.5 para las partes comunes (introducción, tabla de complejidad, método, ronda sorpresa y límites).

| Archivo | Qué es |
| --- | --- |
| `reporte.tex` | el reporte |
| `upyreporte.sty` | plantilla UPY (no se toca) |
| `logos/` | logos de la portada |
| `figuras/` | gráficas del benchmark (copiadas de `benchmark/results/`) |

## Cómo compilar

No hace falta instalar LaTeX:

1. En [Overleaf](https://www.overleaf.com), crea un proyecto nuevo con *New Project → Upload Project*
   y sube un `.zip` de esta carpeta `report/`.
2. En *Menu → Compiler*, elige **pdfLaTeX**.
3. Dale a *Recompile* dos veces, porque la portada y el "página X de Y" necesitan dos pasadas.

Si tienes LaTeX instalado: `latexmk -pdf reporte.tex`.

## Qué falta y de quién es

Cada parte pendiente sale en el PDF como un recuadro dorado **"Por escribir — Nombre"**.
Escribe tu texto donde está el recuadro y borra la línea `\porescribir{...}{...}`.

| Sección | Quién |
| --- | --- |
| 1. Almacenamiento e índices (DynamicArray, HashTable, Trie) | Román |
| 1. Grafo e historial | Gabriel |
| 2. Tabla de complejidad: confirmar las filas con † | dueño de cada fila |
| 3. Benchmark: arnés, hash y trie contra fuerza bruta, punto de equilibrio | Gabriel (Román da los números de su pilar) |
| 4. Fuzzy / LRU | Román / Gabriel |
| 5. Ronda sorpresa: qué pasó | los tres, el día del pitch |
| 6. Límites de su pilar | Román, Gabriel |
| Apéndice: AI log | Román |

Para agregar una gráfica, cópiala a `figuras/` y úsala con
`\includegraphics[width=\textwidth]{figuras/nombre.png}`, igual que las de Felipe.
