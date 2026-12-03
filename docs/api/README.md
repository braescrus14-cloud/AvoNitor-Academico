# API

La referencia completa se genera sola: con la API encendida, abre
http://localhost:8000/docs (Swagger) o http://localhost:8000/redoc.

Convenciones:
- Todo bajo `/api/v1`. Recursos en plural e inglés: `/api/v1/devices`, `/api/v1/alerts`.
- Fechas en ISO 8601 UTC; unidades del Sistema Internacional.
- Errores con cuerpo `{"detail": "..."}` y el código HTTP que corresponda.
