// Configuración del nodo desde el celular: portal cautivo (WiFiManager) y NVS.
//
// El portal es una red Wi-Fi ABIERTA «AvoNitor-XXXX» que solo existe:
//   - en el primer arranque (sin configuración guardada), o
//   - cuando alguien mantiene presionado BOOT 5 s con el nodo encendido,
// y se cierra sola a los 5 min. La protección es la presencia física y el tiempo
// corto, no una contraseña (ver README: no hay forma segura de mostrarle una
// clave a la persona sin computador). Por eso el formulario nunca muestra lo
// guardado del broker: un campo vacío conserva el valor anterior.
#pragma once

#include "node_config.h"

class WiFiManager;
class WiFiManagerParameter;

class Provisioning {
 public:
  // Lee la configuración de la NVS. Devuelve true si está completa.
  bool load(NodeConfig& config);

  // Lee el certificado de la CA del broker (PEM) en `out`. Devuelve false si no
  // hay ninguno guardado. Va aparte de NodeConfig porque mide hasta 2,4 KB y solo
  // hace falta con TLS.
  bool loadCaCert(char* out, size_t out_size);

  // true si el driver Wi-Fi tiene una red guardada (WiFiManager la deja en la
  // NVS del propio driver Wi-Fi del ESP32).
  bool hasWifiCredentials();

  // true (una sola vez) si el arranque anterior pidió abrir el portal.
  bool consumePortalRequest();

  // Deja la marca para abrir el portal y reinicia el nodo.
  [[noreturn]] void restartIntoPortal();

  // Borra la configuración (NVS del nodo y red Wi-Fi) y reinicia: el nodo
  // vuelve a abrir el portal como si fuera nuevo.
  [[noreturn]] void factoryResetAndRestart();

  // Abre el portal sin bloquear; `current` es lo guardado.
  void startPortal(const NodeConfig& current);
  bool portalActive() const { return wifi_manager_ != nullptr; }

  // Llamar en cada vuelta del bucle mientras el portal esté activo. Al guardar o
  // al cumplirse el tiempo, reinicia el nodo para arrancar con lo guardado.
  void processPortal();

 private:
  void saveForm();
  // Guarda lo pegado como código de conexión (ADR 0014). El código manda: lo que
  // no trae (usuario vacío del broker local) queda vacío, no con lo de antes.
  void saveCode(const char* code);
  // Revisa el certificado (si viene) y guarda todo o nada.
  void commit(const NodeConfig& next, const char* ca_input);
  bool store(const NodeConfig& config);

  NodeConfig current_;
  WiFiManager* wifi_manager_ = nullptr;
  WiFiManagerParameter* params_[10] = {};
  bool form_saved_ = false;
  bool save_finished_ = false;
};
