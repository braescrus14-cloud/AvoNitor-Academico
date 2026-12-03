# 0009 · Base de datos en Supabase

**Estado:** aceptada · 2026-11-14 · reemplaza la mención a Neon de la fila *Base de datos* del [ADR 0002](0002-stack-tecnologico.md)

## Contexto
El ADR 0002 eligió PostgreSQL con **Neon** en la nube. Desde entonces el equipo configuró la
base de datos en **Supabase** (PostgreSQL gestionado): `.env.example`, `infra/compose.yaml`,
[`infra/README.md`](../../../infra/README.md) y la
[guía del entorno local](../../guias/entorno-local.md) ya la usan, y el Compose no levanta
ningún PostgreSQL propio. El ADR seguía diciendo Neon, así que la documentación no coincidía.

## Decisión
- La base de datos de AvoNitor es **PostgreSQL gestionado en Supabase**. Se sigue usando
  como PostgreSQL normal: SQLAlchemy 2 y migraciones de Alembic desde `packages/core`. No se
  usan la API REST, la autenticación ni el almacenamiento de Supabase: la web solo habla con
  la API ([vision-general.md](../vision-general.md)).
- La conexión es una sola variable, **`DATABASE_URL`**, con la cadena del *Session pooler*
  (puerto 5432, IPv4, `sslmode=require`) y el esquema `postgresql+psycopg://`, como explica
  `.env.example`.
- **Las credenciales solo van en `.env`** (ignorado por git) o en las variables del servidor.
  Nunca en el código, en `compose.yaml`, en un Dockerfile, en una prueba ni en la
  documentación: `.env.example` lleva solo un valor falso evidente.

## Consecuencias
- Nadie instala PostgreSQL en su equipo; cada persona usa la cadena del proyecto de Supabase
  del equipo (o uno propio para pruebas).
- El *Transaction pooler* (6543) no sirve porque no admite las sentencias preparadas de
  psycopg, y la conexión directa solo responde por IPv6.
- Si se cambia de proveedor, basta con otra `DATABASE_URL` de PostgreSQL: el código no
  depende de Supabase.
- Si una clave de la base de datos se sube por error, se rota en Supabase de inmediato;
  borrarla en otro commit no basta ([`CONTRIBUTING.md`](../../../CONTRIBUTING.md)).
