# Documentación de AvoNitor

| Sección | Contenido |
|---|---|
| [Arquitectura](arquitectura/vision-general.md) | Componentes, cómo se comunican y cómo se despliegan |
| [Dominios](arquitectura/dominios.md) | Áreas del negocio (riego, alertas, plagas…) y sus responsabilidades |
| [Decisiones (ADR)](arquitectura/decisiones/README.md) | Por qué elegimos cada tecnología |
| [Requisitos y casos de uso](requisitos.md) | Actores, RF, RNF, reglas operativas, diagrama y casos de uso vigentes |
| [Seguimiento de requisitos](use_cases/README.md) | Dónde se implementa y en qué estado está cada RF y RNF de `requisitos.md` |
| [Diseño de la web](diseno/README.md) | Pantallas, navegación y datos que necesita la aplicación web |
| [Entorno local](guias/entorno-local.md) | Instalar y ejecutar todo en tu equipo |
| [Pruebas de la interfaz](guias/pruebas-interfaz.md) | Qué revisar en cada pantalla y cómo reportar un hallazgo |
| [Despliegue](despliegue/README.md) | Requisitos de los servidores del CIAI y qué cumple cada componente |
| [Hardware](hardware/README.md) | Materiales, conexiones y pines |
| [Agronomía](agronomia/umbrales.md) | Umbrales del cultivo por variedad, con sus fuentes |
| [ML](ml/README.md) | Datos, etiquetado, métricas y versiones de modelos |
| [API](api/README.md) | Notas de la API (la referencia completa está en `/docs` de la API) |
| [Equipo](equipo/roles.md) | Roles y responsables |

Reglas de trabajo: [`CONTRIBUTING.md`](../CONTRIBUTING.md). Contratos de mensajes:
[`contracts/`](../contracts/README.md).

**Regla:** si cambias cómo funciona algo, actualiza su documento en el mismo PR.
