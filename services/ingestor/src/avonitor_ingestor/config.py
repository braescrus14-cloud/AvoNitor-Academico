"""Configuración del ingestor, leída del `.env`."""

import ssl

from pydantic_settings import BaseSettings, SettingsConfigDict


class IngestorSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../../.env"), extra="ignore")

    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: str = ""
    mqtt_password: str = ""
    # MQTT sobre TLS (normalmente en el 8883), como el broker gestionado de producción
    # (ADR 0011). El certificado se verifica siempre con las CA del sistema.
    mqtt_tls: bool = False
    # Id fijo con el que el broker reconoce la sesión persistente del ingestor y le guarda
    # los mensajes QoS 1 mientras está desconectado. Dos ingestores con el mismo id se
    # desconectan entre sí: cada instancia necesita el suyo.
    mqtt_client_id: str = "avonitor-ingestor"
    # Cada cuánto busca órdenes de riego por enviar (ADR 0008, sondeo). Cada vuelta son
    # consultas a Supabase, que cobra el tráfico de salida, y corre en los dos servidores: con
    # 10 s una orden sale, en el peor caso, dos refrescos de la web (5 s) después.
    irrigation_dispatch_interval_s: float = 10.0
    # Cada cuánto revisa desconexiones, riegos fallidos y hallazgos del detector. Las alertas
    # por umbral no esperan esta vuelta: se revisan al guardar cada lectura (RNF-04, ≤ 10 s).
    # La desconexión ya espera 3 min de gracia, así que 60 s más no cambian el aviso.
    alert_check_interval_s: float = 60.0

    def tls_context(self) -> ssl.SSLContext | None:
        """Contexto TLS que verifica el certificado y el nombre del broker; `None` sin TLS.

        No hay opción para saltarse la verificación: con ella, cualquiera en el camino podría
        hacerse pasar por el broker y mandar órdenes de riego a los nodos.
        """
        return ssl.create_default_context() if self.mqtt_tls else None


settings = IngestorSettings()
