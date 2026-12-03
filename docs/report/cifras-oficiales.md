# Cifras oficiales del benchmark

Fuente única de cifras para el reporte, las slides y la demo. Todas salen de
`benchmark/results/oficial/bench.csv`. Si una cifra no está aquí, se saca de
ese CSV, no de una corrida propia.

## La corrida

| | |
|---|---|
| Código medido | `main` en `db336af`. Es el mismo código que en `698be4a`, el SHA que anunció Felipe: después solo entraron el #14 y el #15, que tocan `report/reporte.tex` y `AI_LOG.md` |
| Comando | `python3 -m benchmark.bench`, completo, sin `--quick` |
| Fecha | 2 dic 2026, de 20:44:23 a 20:52:49 CST (8.5 min) |
| Máquina | laptop de Gabriel conectada a la corriente, AMD A9-9425 (2 núcleos), 6.7 GiB de RAM, Python 3.14.4 |
| Datos | `CPdescarga.txt`, 159,527 registros, 31,860 CP distintos |
| Tamaños | n = 1,000, 10,000, 50,000 y 159,527 (catálogo completo) |
| Método | mínimo de 5 repeticiones, `SEED = 26`; consulta = tiempo del lote / número de consultas |
| Gráficas | `charts.py` de `gabriel` (ad014f8); `felipe_charts.py` y `roman_charts.py` de `main` |

Archivos en `benchmark/results/oficial/`: `bench.csv` (todo), `felipe.csv`,
`roman.csv` y `lru.csv` (separados de `bench.csv`, porque `bench.py` no escribe
los dos últimos), `corrida.log` y las PNG de las slides 3, 4, 5 y 7.

Unidades: µs = microsegundos, ms = milisegundos, MB = 10⁶ bytes (memoria
pico de `tracemalloc` al construir). «est.» = fila estimada (`estimated = 1`).

## Tabla compacta para el recuadro del arnés (Gabriel)

Catálogo completo (n = 159,527). Equilibrio = construcción / (consulta
lineal − consulta con índice).

| Caso | Índice | Consulta con índice | Línea base | Veces más rápido | Equilibrio (consultas) |
|---|---|---|---|---|---|
| Búsqueda exacta | Tabla hash | 2.59 µs | 13.16 ms | 5,086× | 18 |
| Búsqueda exacta | AVL | 4.98 µs | 13.16 ms | 2,644× | 85 |
| Rango | AVL | 0.184 ms | 16.88 ms | 92× | 67 |
| Autocompletar (3 letras, k = 10) | Trie | 19.2 µs | 1.63 ms ¹ | 85× ¹ | 1,139 ¹ |
| Fuzzy, tolerancia 1 | Trie podado | 6.06 ms | 8,163 ms ² | 1,347× | 0.2 |
| Fuzzy, tolerancia 2 | Trie podado | 31.1 ms | 8,405 ms ² | 270× | 0.2 |

¹ Línea base con corte en k: el ahorro es el mínimo, así que el equilibrio es
cota superior y las veces más rápido, cota inferior.
² 1 corrida de 2 consultas (ver Notas del método).

El BST de rango no entra en la tabla: con el catálogo completo es estimado
(1.4×, equilibrio 86,331 est.). El último punto medido es n = 10,000, con
70,302 consultas. Con n = 1,000 nunca se paga: es más lento que el filtro
lineal.

## Construcción (catálogo completo)

| Estructura | Tiempo | Memoria pico | Detalle |
|---|---|---|---|
| `load_records` | 0.600 s | — | 159,527 registros |
| Tabla hash (CP) | 233.8 ms | 7.36 MB | 31,860 claves |
| Trie (colonias) | 1,832 ms | 52.2 MB | 689,725 nodos, 85,701 nombres distintos |
| AVL (CP) | 1,116.6 ms | 10.46 MB | altura 15, 31,845 rotaciones |
| BST (CP, en orden del archivo) | 428.9 s (est.) | — | altura 31,860 (est.) |

La construcción del AVL la mide Felipe en el caso de rango; el equilibrio de la
búsqueda exacta con AVL usa esa misma cifra.

## Felipe: rangos, ordenamiento y Top-K

**Rango (BST contra AVL contra filtro lineal)**

| n | AVL: consulta | BST: consulta | Lineal | AVL: altura | BST: altura | AVL: construcción | BST: construcción |
|---|---|---|---|---|---|---|---|
| 1,000 | 0.033 ms | 0.208 ms | 0.060 ms | 10 | 720 | 7.3 ms | 48.6 ms |
| 10,000 | 0.106 ms | 1.116 ms | 1.160 ms | 12 | 2,986 | 76.6 ms | 3.09 s |
| 50,000 | 0.174 ms | 3.07 ms (est.) | 5.29 ms | 14 | 8,221 (est.) | 304.2 ms | 42.7 s (est.) |
| 159,527 | 0.184 ms | 11.9 ms (est.) | 16.88 ms | 15 | 31,860 (est.) | 1,116.6 ms | 428.9 s (est.) |

Comparaciones al construir con el catálogo completo: AVL 2,234,847; BST
2,482,245,188 (est.). Memoria pico del AVL: 10.46 MB. Pendiente medida de la
consulta de rango: AVL 0.35, BST 0.73 (con los puntos estimados), lineal 1.11.

**Ordenamiento (catálogo completo, 159,527)**

| Algoritmo | Orden del archivo | Revuelto (SEED) |
|---|---|---|
| Merge sort | 1.24 s | 1.46 s |
| Heap sort | 2.90 s | 3.44 s |
| Insertion sort | 2,377 s (est.) | 2,664 s (est.) |
| `sorted()` (línea base de la biblioteca) | 0.125 s | 0.352 s |

Insertion sort se mide hasta n = 10,000 (9.34 s en orden del archivo, 10.47 s
revuelto) y arriba se estima con t(n) = t(10⁴)·(n/10⁴)².

**Top-K (K = 10)**

| Caso | Heap | Ordenar todo | Veces más rápido |
|---|---|---|---|
| Municipios con más colonias (2,478 municipios) | 1.42 ms | 14.65 ms | 10.3× |
| Escalamiento, n = 159,527 | 64.5 ms | 1,418 ms | 22× |

## Román: búsqueda exacta, autocompletar y fuzzy

**Búsqueda exacta por CP**

| n | Hash | AVL | Lineal | Hash: veces | Hash: equilibrio | AVL: equilibrio |
|---|---|---|---|---|---|---|
| 1,000 | 1.7 µs | 1.5 µs | 0.039 ms | 22.6× | 50 | 197 |
| 10,000 | 1.8 µs | 2.9 µs | 0.82 ms | 447× | 17 | 94 |
| 50,000 | 2.5 µs | 5.0 µs | 4.21 ms | 1,683× | 15 | 72 |
| 159,527 | 2.6 µs | 5.0 µs | 13.16 ms | 5,086× | 18 | 85 |

Pendiente medida: hash 0.09 (teórica 0), AVL 0.25 (teórica 0.1: log n entre
1,000 y 159,527), lineal 1.15 (teórica 1).

Estadísticas de la tabla hash con el catálogo completo: 31,860 claves, factor
de carga 0.486, cadena promedio 1.46, cadena máxima 6.

**Autocompletar (prefijo de 3 letras, k = 10, 100 prefijos)**

| n | Trie | Recorrido con corte en k | Veces | Equilibrio |
|---|---|---|---|---|
| 1,000 | 13.5 µs | 0.054 ms | 4.0× | 292 |
| 10,000 | 14.0 µs | 0.40 ms | 28.4× | 274 |
| 50,000 | 19.3 µs | 0.72 ms | 37.3× | 764 |
| 159,527 | 19.2 µs | 1.63 ms | 84.9× | 1,139 |

Pendiente medida: trie 0.08 (teórica 0), recorrido con corte en k 0.65
(teórica 1 en el peor caso; corta al juntar k).

**Memoria y tamaño del trie**

| n | Nodos | Nombres distintos | Memoria pico | Construcción |
|---|---|---|---|---|
| 1,000 | 9,468 | 939 | 0.68 MB | 11.7 ms |
| 10,000 | 64,391 | 7,430 | 4.78 MB | 105.2 ms |
| 50,000 | 246,088 | 29,809 | 18.5 MB | 534.6 ms |
| 159,527 | 689,725 | 85,701 | 52.2 MB | 1,832 ms |

La tabla hash pesa 0.13, 0.61, 1.96 y 7.36 MB en los mismos tamaños.

**Fuzzy (20 nombres con una letra cambiada)**

| n | d = 1: trie podado | d = 1: lineal | d = 1: nodos visitados | d = 2: trie podado | d = 2: lineal | d = 2: nodos visitados |
|---|---|---|---|---|---|---|
| 1,000 | 1.44 ms | 61 ms | 2.85 % | 3.73 ms | 62 ms | 7.05 % |
| 10,000 | 2.38 ms | 452 ms | 0.85 % | 8.88 ms | 477 ms | 3.16 % |
| 50,000 | 4.28 ms | 2,778 ms ² | 0.34 % | 18.9 ms | 2,855 ms ² | 1.55 % |
| 159,527 | 6.06 ms | 8,163 ms ² | 0.15 % | 31.1 ms | 8,405 ms ² | 0.82 % |

Veces más rápido con el catálogo completo: 1,347× (d = 1) y 270× (d = 2).
Equilibrio: 0.2 consultas en todos los tamaños (una sola consulta lineal
cuesta más que construir el trie). Pendiente medida: trie podado 0.29 y 0.42,
sin teórica (su costo depende de cuánto poda, no directamente de n); lineal
0.98 (teórica 1).

## Gabriel: LRU

Tasa de aciertos con 10,000 consultas, `SEED = 26`. Corriente sesgada: el
2 % de los CP distintos (637 de 31,860 con el catálogo completo) recibe cada
consulta con probabilidad 0.8; si no, se sortea cualquier CP. Uniforme: cualquier
CP. Catálogo completo:

| Corriente | Capacidad 10 | Capacidad 100 | Capacidad 1,000 |
|---|---|---|---|
| Sesgada | 0.84 % | 9.40 % | 70.69 % |
| Uniforme | 0.02 % | 0.26 % | 2.86 % |

Con menos registros el grupo popular es más chico y la tasa sube: con
n = 10,000, sesgada 10.67 %, 76.52 % y 84.34 %. Con n = 1,000 no se mide la
capacidad 1,000, porque no es menor que los CP distintos.

## Notas del método

- **Autocompletar con corte en k.** La línea base de Román para al juntar k
  resultados, así que el ahorro medido por consulta es el mínimo: las veces
  más rápido son cota inferior y el punto de equilibrio, cota superior.
- **Fuzzy lineal de 1 corrida.** Arriba de n = 10,000, la búsqueda lineal del
  fuzzy es 1 corrida de 2 consultas (no el mínimo de 5) por costo: cada
  consulta tarda unos 8 s con el catálogo completo. El CSV no lo marca; la
  gráfica y el resumen sí.
- **Arranque en frío del LRU.** La tasa incluye los fallos del principio, con
  la caché vacía. Es determinista: la semilla fija la corriente y no hay
  repeticiones.
- **Estimados.** BST con n ≥ 50,000 (comparaciones exactas por el costo
  medido de cada una) e insertion sort con n > 10,000 (cuadrático a partir
  de n = 10⁴). En el CSV llevan `estimated = 1`.
- **Equilibrio por estructura.** La construcción de hash y trie la mide Román
  en el caso `build`; la del AVL, Felipe en `range`. La línea base es la fila
  `linear` del mismo caso y n.
