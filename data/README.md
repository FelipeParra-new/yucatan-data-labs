`CPdescarga.txt`: Catálogo Nacional de Códigos Postales de Correos de México (SEPOMEX),
descargado el 30 de noviembre de 2026 del sitio oficial de Correos de México
(consulta de códigos postales → "Todos" los estados, formato TXT). Gratuito.

- 159,527 asentamientos, 31,860 CP distintos, 2,478 municipios, 32 estados.
- Codificación latin-1, campos separados por `|`.
- Línea 1: aviso legal. Línea 2: encabezado. Desde la línea 3: datos, ya ordenados por CP.
- Ojo: hay nombres de municipio repetidos en varios estados (2,337 nombres para 2,478
  municipios, p. ej. Benito Juárez). Para contar o agrupar municipios usen
  municipio + estado como clave.
