# Entorno local

## 1. Requisitos

| Herramienta | Versión | Para qué |
|---|---|---|
| Git | reciente | Control de versiones |
| [uv](https://docs.astral.sh/uv/) | reciente | Python y dependencias (instala Python 3.12 solo) |
| Node.js | 22 o superior | Web |
| Docker o Podman | reciente | Broker MQTT y, si quieres, toda la aplicación en contenedores. Con Podman: `podman compose` (necesita `podman-compose`) en lugar de `docker compose`; `infra/local/start.sh` lo elige solo |
| VS Code | — | Acepta las extensiones recomendadas al abrir el repo |

> ⚠️ Clona el repositorio en una ruta **sin `:` ni caracteres raros** (por ejemplo
> `~/proyectos/AvoNitor`). Los dos puntos rompen npm y Vitest.

## 2. Primera vez

```bash
git clone https://github.com/Araxel19/AvoNitor.git && cd AvoNitor
git switch staging
cp .env.example .env            # pon en DATABASE_URL la cadena de Supabase
uv sync --all-packages          # Python: core, api, ingestor, inference, ml, simulador
uv run pre-commit install       # revisiones automáticas antes de cada commit
(cd apps/web && npm install)
docker compose -f infra/compose.yaml --env-file .env up -d mqtt
```

La base de datos está en Supabase; no hay PostgreSQL local. Para levantar la aplicación
completa en contenedores (web en http://localhost:8080) usa `up -d --build` sin nombrar
servicios; detalle en [`infra/README.md`](../../infra/README.md).

## 3. Día a día

| Qué | Comando (desde la raíz) |
|---|---|
| **Todo de una vez**, con base local y datos de prueba | `bash infra/local/start.sh` (ver [README](../../README.md#probar-la-plataforma-en-local)) |
| API | `uv run --package avonitor-api fastapi dev services/api/src/avonitor_api/main.py` → http://localhost:8000/docs |
| Ingestor | `uv run --package avonitor-ingestor avonitor-ingestor` |
| Simulador de nodos | `uv run --package avonitor-node-simulator avonitor-node-simulator --nodes nodo-01,nodo-02` (opciones en [`tools/node-simulator`](../../tools/node-simulator/README.md)) |
| Puente serie (un ESP32 por USB en modo recolección, como nodo) | `uv run --package avonitor-node-simulator avonitor-node-bridge --port COM3 --farm finca-uts --node nodo-esp32` (el nodo tiene que estar registrado; ver [`tools/node-simulator`](../../tools/node-simulator/README.md#puente-con-un-esp32-por-usb)) |
| Inferencia | `uv run --package avonitor-inference fastapi dev services/inference/src/avonitor_inference/main.py --port 8100` |
| Web | `cd apps/web && npm run dev` → http://localhost:5173 |
| Migraciones | `cd packages/core && uv run alembic upgrade head` |
| Pruebas Python | `uv run pytest` |
| Estilo Python | `uv run ruff check --fix . && uv run ruff format .` |
| Pruebas web | `cd apps/web && npm test && npm run lint` |

Solo levanta lo que necesitas: quien trabaja en la web puede usar solo la API; quien
trabaja en el firmware, solo el broker y el ingestor; quien trabaja en el backend, el broker,
el ingestor y el simulador, sin placa.

## 4. Probar una placa ESP32 real

Con el broker de producción (EMQX) la placa solo necesita un Wi-Fi de 2,4 GHz con internet: se
conecta desde **Sistema › Conectar nodo** de la web publicada, sin nada de esto. En local, la
placa le habla al broker de tu PC, así que los dos tienen que estar en la misma red:

1. **Desconecta la bomba del relé:** este firmware maneja el relé.
2. Levanta la plataforma con la placa: `bash infra/local/start.sh --placa`. Abre el broker a la
   red (sin contraseña: solo mientras pruebas) y al final dice la IP que usará la placa. Si
   eligió otra red, dala tú: `PLACA_HOST=192.168.0.15 bash infra/local/start.sh --placa`.
3. **Windows:** abre el puerto 1883 en el firewall una vez, en PowerShell como administrador,
   y deja la red Wi-Fi como «Privada»:

   ```powershell
   New-NetFirewallRule -DisplayName "AvoNitor MQTT" -Direction Inbound -Protocol TCP -LocalPort 1883 -Action Allow -Profile Private
   ```

4. En la web local (admin): **Sistema › Conectar nodo**, elige el nodo (`nodo-01` ya está dado
   de alta), **Preparar código** y **Copiar código**. El broker local no pide usuario, así que
   no hay paso de EMQX.
5. Carga el firmware (`cd firmware/sensor-node && pio run -e esp32dev -t upload`), conecta el
   celular a la red `AvoNitor-XXXX`, elige el Wi-Fi, pega el código y toca **Guardar**
   ([README del firmware](../../firmware/sensor-node/README.md#configurar-un-nodo-desde-el-celular)).
6. Vuelve a **Conectar nodo**: la prueba en vivo dice si se conectó, si llegó la lectura, si
   responden los sensores y la señal.

Si no conecta (el LED parpadea rápido):

- **Red de 5 GHz:** el ESP32 solo ve las de 2,4 GHz.
- **La red aísla a los equipos** (pasa en redes de universidad o de invitados): usa el punto de
  acceso del celular en 2,4 GHz para el PC y la placa, vuelve a correr el paso 2 (cambia la IP)
  y pega un código nuevo.
- **Cambió la IP del PC** (otro día, otra red): corre el paso 2 y pega un código nuevo; para
  reabrir el portal, mantén BOOT 5 s.
- **Firewall:** la placa tiene Wi-Fi pero no llega al broker. Revisa el paso 3.
