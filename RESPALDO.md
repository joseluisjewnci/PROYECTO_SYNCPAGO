# Estrategia de copias de seguridad de SyncPago

## Alcance

- **Origen:** PostgreSQL 17.12 alojado en Supabase.
- **Contenido:** estructura y datos del esquema `public`. Si se utilizan Supabase Auth o Storage, su información situada fuera de `public` requiere un respaldo aparte.
- **Responsable:** Mariana Castellanos Parra.
- **Cuándo generar el respaldo:** antes de cada despliegue que cambie la estructura o los datos de la base.
- **Almacenamiento:** carpeta privada de respaldos, fuera del repositorio público. En la rama `backup` se conserva este procedimiento y el resultado de la prueba.
- **Migración de datos:** no aplica mientras se conserve la base actual de Supabase. La restauración en PostgreSQL local se realizó como prueba de recuperación.

## 1. Generar el respaldo de Supabase

En Supabase, abrir **Connect → Session pooler** y copiar el host, puerto, usuario y nombre de la base. Sustituir los marcadores en Git Bash y escribir la contraseña de Supabase cuando se solicite.

```bash
mkdir -p ~/Respaldos/SyncPago && cd ~/Respaldos/SyncPago &&
ARCHIVO="syncpago_$(date +%Y-%m-%d_%H%M%S).dump" &&
PGSSLMODE=require pg_dump \
  -h "TU_HOST" -p "TU_PUERTO" -U "TU_USUARIO" -d "TU_BASE" -W \
  --format=custom --schema=public --file="$ARCHIVO" &&
ls -lh "$ARCHIVO"
```

## 2. Revisar el índice

En la misma ventana, comprobar que el índice se puede leer y que aparecen entradas `TABLE DATA` para las tablas esperadas.

```bash
pg_restore --list "$ARCHIVO" | sed -n '1,16p; /TABLE DATA public/p'
```

## 3. Restaurar en PostgreSQL local

Desde la carpeta del respaldo, crear una base local vacía con la contraseña de PostgreSQL local. Si ya existe una base de pruebas con datos, usar otro nombre de base en los comandos de esta sección y de la verificación.

```bash
createdb -h localhost -p 5432 -U postgres -W syncpago_prueba_respaldo
```

La base local ya incluye el esquema `public`. Para evitar el error de esquema duplicado, la lista de restauración omite solo la instrucción que lo crea. El servidor local también rechazó las instrucciones de metadatos `ALTER COLUMN ... SET (pg_attver=...)`. Para esta prueba se filtraron esas instrucciones en el SQL temporal.

```bash
ARCHIVO="syncpago_2026-11-29_224557.dump"

pg_restore --list "$ARCHIVO" > restauracion.list &&
sed -i '/ SCHEMA - public /s/^/;/' restauracion.list &&
(
  set -o pipefail
  SQL_TEMP=$(mktemp ./syncpago_restore.XXXXXX) || exit 1
  trap 'rm -f -- "$SQL_TEMP"' EXIT

  pg_restore --file=- --no-owner --no-privileges \
    --use-list=restauracion.list "$ARCHIVO" |
    sed -E '/^ALTER TABLE .* ALTER COLUMN .* SET \(pg_attver=[0-9]+\);$/d' \
    > "$SQL_TEMP" || exit 1

  psql -X -h localhost -p 5432 -U postgres -W \
    -d syncpago_prueba_respaldo \
    --single-transaction -v ON_ERROR_STOP=1 -q -f "$SQL_TEMP" &&
  echo "Respaldo restaurado correctamente"
)
```

Para repetir la prueba con otra copia, cambiar el valor de `ARCHIVO`. El SQL temporal se elimina al terminar. La restauración se ejecuta en una sola transacción y el archivo `.dump` se conserva intacto. La prueba verifica la recuperación de los datos con el usuario local de pruebas.

## 4. Verificar las tablas restauradas

```bash
psql -X -h localhost -p 5432 -U postgres -W \
  -d syncpago_prueba_respaldo -v ON_ERROR_STOP=1 \
  -c "
SELECT 'eventos_seguridad' AS tabla, COUNT(*) AS registros FROM public.eventos_seguridad
UNION ALL SELECT 'finanzas', COUNT(*) FROM public.finanzas
UNION ALL SELECT 'gasto', COUNT(*) FROM public.gasto
UNION ALL SELECT 'recordatorio', COUNT(*) FROM public.recordatorio
UNION ALL SELECT 'tipo_gasto', COUNT(*) FROM public.tipo_gasto
UNION ALL SELECT 'trazabilidad', COUNT(*) FROM public.trazabilidad
UNION ALL SELECT 'usuarios', COUNT(*) FROM public.usuarios
ORDER BY tabla;"
```

## 5. Registro de ejecución

| Campo | Resultado |
|---|---|
| Fecha del respaldo | 29 de noviembre de 2026, 22:45:57, hora de Colombia |
| Archivo | `syncpago_2026-11-29_224557.dump` (46 KB) |
| Herramientas | `pg_dump` y `pg_restore` 18.6 |
| Formato | Custom, con compresión gzip |
| Revisión del índice | Entradas `TABLE DATA` para las siete tablas |
| Destino | `syncpago_prueba_respaldo`, PostgreSQL local 18.6 |
| Resultado | Restauración exitosa. La consulta local devolvió los siete conteos. |

| Tabla | Registros restaurados |
|---|---:|
| `eventos_seguridad` | 119 |
| `finanzas` | 1 |
| `gasto` | 10 |
| `recordatorio` | 10 |
| `tipo_gasto` | 19 |
| `trazabilidad` | 19 |
| `usuarios` | 7 |
| **Total** | **185** |