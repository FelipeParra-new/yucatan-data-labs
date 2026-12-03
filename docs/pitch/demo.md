# Demo en vivo — 3 minutos

Gabriel corre `python -m benchmark.demo` antes del reloj. El programa carga el catálogo, construye el Engine, imprime «Listo» y espera Enter: ese Enter arranca los 3 minutos. Cada bloque imprime el nombre y espera otro Enter; entonces salen las consultas, cada una con su tiempo y a lo más cinco líneas. El tiempo del final es la suma de esas consultas, no los 3 minutos. Si se pasan, no se agrega otra consulta.

Román: «97000 sale de la tabla hash y 6700 se completa a cinco dígitos; el trie completa “merid” y corrige “Garcis” a una edición.»

Felipe: «El AVL devuelve el rango de 97000 a 97299 ya ordenado, y el top 5 de municipios sale del conteo con el heap.»

Gabriel: «A dos saltos de Mérida responde el BFS; la ruta a Kanasín la arma Dijkstra y a Campeche no hay camino. El historial deshace y rehace, y el lote sigue aunque una consulta esté mal escrita.»
