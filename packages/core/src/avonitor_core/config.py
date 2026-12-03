from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class CoreSettings(BaseSettings):
    """Configuración que necesita la lógica de negocio, sin importar quién la ejecute."""

    model_config = SettingsConfigDict(env_file=(".env", "../../.env"), extra="ignore")

    database_url: str = "postgresql+psycopg://avonitor:avonitor@localhost:5432/avonitor"
    # Conexiones que cada proceso guarda abiertas (`db_pool_size`) y las que abre de más en
    # un pico (`db_max_overflow`). El session pooler de Supabase reparte un cupo fijo entre
    # todos los procesos de los dos servidores (api, ingestor, recomendación y clima en cada
    # uno); con el valor por defecto de SQLAlchemy (5 + 10) lo llenaban y la API respondía
    # 500 con EMAXCONNSESSION. Con 2 + 3 quedan 8 abiertas por servidor.
    db_pool_size: int = 2
    db_max_overflow: int = 3
    inference_url: str = "http://localhost:8100"
    weather_base_url: str = "https://api.open-meteo.com/v1/forecast"
    # [PROVISIONAL] (P-30): días que se guarda cada pronóstico; 0 los guarda todos. 90 días como
    # el histórico y la retención propuesta de `rejected_readings`, hasta que se decida.
    weather_forecast_retention_days: int = Field(default=90, ge=0)
    # Broker al que se conectan los nodos, para el código de conexión (ADR 0014). Es el host
    # público del broker gestionado (ADR 0011), no el del ingestor: en local, la IP del PC en la
    # red de la placa. Vacío = el código no se puede preparar.
    node_mqtt_host: str = Field(default="", max_length=64)
    # 8883 es MQTT sobre TLS y exige `node_mqtt_ca_cert`; 1883 solo para el broker de desarrollo.
    node_mqtt_port: int = Field(default=8883, ge=1, le=65535)
    # PEM de la CA raíz del broker (pública, no es un secreto). Puede ir en una sola línea: el
    # nodo lo vuelve a armar (`normalizeCaCert` del firmware).
    node_mqtt_ca_cert: str = Field(default="", max_length=2400)


settings = CoreSettings()
