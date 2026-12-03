# 0001 · Monorepo

**Estado:** aceptada · 2026-09-24

## Contexto
Equipo de 5 personas trabajando en firmware, backend, web e IA que dependen de los mismos
contratos de datos.

## Decisión
Un solo repositorio con carpetas por componente (`apps/`, `services/`, `packages/`, `ml/`,
`firmware/`, `contracts/`, `infra/`, `docs/`). Python se maneja como *uv workspace*.

## Consecuencias
- Un cambio de contrato y sus adaptaciones van en el mismo PR.
- El CI solo corre lo que cambió (filtros por ruta).
- Cada componente sigue siendo desplegable por separado.
