#include "provisioning.h"

#include <Arduino.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiManager.h>
#include <esp_system.h>
#include <esp_wifi.h>
#if __has_include(<esp_mac.h>)
#include <esp_mac.h>  // esp_read_mac en ESP-IDF 5; en la 4.4 está en esp_system.h.
#endif

#include "connection_code.h"
#include "defaults.h"

namespace {

constexpr const char* kNamespace = "avonitor";
constexpr const char* kKeyHost = "mqtt_host";
constexpr const char* kKeyPort = "mqtt_port";
constexpr const char* kKeyUser = "mqtt_user";
constexpr const char* kKeyPassword = "mqtt_pass";
constexpr const char* kKeyFarm = "farm_id";
constexpr const char* kKeyNode = "node_id";
constexpr const char* kKeyCaCert = "mqtt_ca";

// Marca en la RAM del RTC: sobrevive a ESP.restart() pero no a un corte de luz,
// así que el portal no se abre solo si el nodo se reinicia por un apagón.
constexpr uint32_t kPortalRequestMagic = 0xA70C0F16;
RTC_NOINIT_ATTR uint32_t g_portal_request;

// Campos del formulario: el usuario y la contraseña van con autocomplete
// apagado y la contraseña como type='password' (enmascarada).
constexpr const char* kAttrPassword = "type='password' autocomplete='off' placeholder='Vacío = no cambiarla'";
constexpr const char* kAttrKeep = "autocomplete='off' placeholder='Vacío = no cambiarlo'";
constexpr const char* kAttrId = "autocomplete='off' placeholder='minúsculas, números y guiones'";
constexpr const char* kAttrPort = "inputmode='numeric'";
constexpr const char* kAttrCode =
    "autocomplete='off' autocapitalize='off' spellcheck='false' placeholder='AVN1.…'";
constexpr const char* kHelpHtml =
    "<p><b>Pega aquí el código de conexión</b> que da AvoNitor en Sistema › Fincas y nodos › "
    "Conectar. Con el código no hace falta llenar nada más.</p>";
constexpr const char* kManualHtml =
    "<p>Sin código: los datos del servidor te los da la persona que administra la finca. "
    "Si dejas un campo vacío, el nodo conserva lo que ya tenía guardado.</p>";

// Rutas de WiFiManager que no deben existir en un portal abierto: /update y /u
// dejan cargar un firmware cualquiera, /erase borra el Wi-Fi e /info muestra
// datos del equipo. WiFiManager las registra siempre (aunque no estén en el
// menú); el servidor web atiende la primera ruta registrada, así que estas
// respuestas 404 se registran antes que las suyas.
const char* const kBlockedRoutes[] = {"/update", "/u", "/erase", "/info"};

void portalApName(char* out, size_t out_size) {
  uint8_t mac[6] = {};
  esp_read_mac(mac, ESP_MAC_WIFI_STA);
  snprintf(out, out_size, "%s%02X%02X", PORTAL_AP_PREFIX, mac[4], mac[5]);
}

void readString(Preferences& prefs, const char* key, char* out, size_t out_size) {
  out[0] = '\0';
  if (prefs.isKey(key)) prefs.getString(key, out, out_size);
}

const char* formError(FormResult result) {
  switch (result) {
    case FormResult::InvalidHost:
      return "el servidor no es un nombre o IP válido";
    case FormResult::InvalidPort:
      return "el puerto debe ser un número de 1 a 65535";
    case FormResult::InvalidFarmId:
      return "el id de la finca debe tener de 3 a 40 letras, números o guiones";
    case FormResult::InvalidNodeId:
      return "el id del nodo debe tener de 3 a 40 letras, números o guiones";
    case FormResult::TooLong:
      return "un campo es demasiado largo";
    default:
      return "";
  }
}

}  // namespace

bool Provisioning::load(NodeConfig& config) {
  config = NodeConfig{};
  Preferences prefs;
  // Solo lectura: si el espacio no existe todavía, begin() falla y la
  // configuración queda vacía (primer arranque).
  if (prefs.begin(kNamespace, true)) {
    readString(prefs, kKeyHost, config.mqtt_host, sizeof(config.mqtt_host));
    config.mqtt_port = prefs.getUShort(kKeyPort, 0);
    readString(prefs, kKeyUser, config.mqtt_user, sizeof(config.mqtt_user));
    readString(prefs, kKeyPassword, config.mqtt_password, sizeof(config.mqtt_password));
    readString(prefs, kKeyFarm, config.farm_id, sizeof(config.farm_id));
    readString(prefs, kKeyNode, config.node_id, sizeof(config.node_id));
    prefs.end();
  }
  return isComplete(config);
}

bool Provisioning::loadCaCert(char* out, size_t out_size) {
  out[0] = '\0';
  Preferences prefs;
  if (prefs.begin(kNamespace, true)) {
    readString(prefs, kKeyCaCert, out, out_size);
    prefs.end();
  }
  return out[0] != '\0';
}

bool Provisioning::store(const NodeConfig& config) {
  Preferences prefs;
  if (!prefs.begin(kNamespace, false)) return false;
  const bool ok = prefs.putString(kKeyHost, config.mqtt_host) > 0 &&
                  prefs.putUShort(kKeyPort, config.mqtt_port) > 0 &&
                  prefs.putString(kKeyUser, config.mqtt_user) == strlen(config.mqtt_user) &&
                  prefs.putString(kKeyPassword, config.mqtt_password) == strlen(config.mqtt_password) &&
                  prefs.putString(kKeyFarm, config.farm_id) > 0 &&
                  prefs.putString(kKeyNode, config.node_id) > 0;
  prefs.end();
  return ok;
}

bool Provisioning::hasWifiCredentials() {
  WiFi.mode(WIFI_STA);
  wifi_config_t wifi_config = {};
  if (esp_wifi_get_config(WIFI_IF_STA, &wifi_config) != ESP_OK) return false;
  return wifi_config.sta.ssid[0] != '\0';
}

bool Provisioning::consumePortalRequest() {
  const bool requested =
      esp_reset_reason() == ESP_RST_SW && g_portal_request == kPortalRequestMagic;
  g_portal_request = 0;
  return requested;
}

void Provisioning::restartIntoPortal() {
  Serial.println(F("[config] se abrirá el portal de configuración"));
  g_portal_request = kPortalRequestMagic;
  Serial.flush();
  ESP.restart();
  while (true) {
  }
}

void Provisioning::factoryResetAndRestart() {
  Serial.println(F("[config] borrando la configuración del nodo"));
  Preferences prefs;
  if (prefs.begin(kNamespace, false)) {
    prefs.clear();
    prefs.end();
  } else {
    Serial.println(F("[config] ERROR: no se pudo abrir la NVS para borrarla"));
  }
  // Borra la red Wi-Fi que guardó el driver en su propia NVS.
  WiFi.mode(WIFI_STA);
  WiFi.disconnect(true, true);
  g_portal_request = 0;
  Serial.flush();
  ESP.restart();
  while (true) {
  }
}

void Provisioning::startPortal(const NodeConfig& current) {
  current_ = current;
  form_saved_ = false;
  save_finished_ = false;

  char port_text[6];
  snprintf(port_text, sizeof(port_text), "%u",
           static_cast<unsigned>(current.mqtt_port != 0 ? current.mqtt_port : MQTT_DEFAULT_PORT));

  // Los datos del broker nunca se muestran: un campo vacío los conserva. El
  // puerto y los ids no son secretos y se muestran para que la persona los revise.
  params_[0] = new WiFiManagerParameter(kHelpHtml);
  params_[1] = new WiFiManagerParameter("code", "Código de conexión", "", kConnectionCodeMaxLen, kAttrCode);
  params_[2] = new WiFiManagerParameter(kManualHtml);
  params_[3] = new WiFiManagerParameter("mqtt_host", "Servidor (nombre o IP)", "", kHostMaxLen, kAttrKeep);
  params_[4] = new WiFiManagerParameter("mqtt_port", "Puerto (1883; 8883 con cifrado)", port_text, 5, kAttrPort);
  params_[5] = new WiFiManagerParameter("mqtt_user", "Usuario del servidor", "", kUserMaxLen, kAttrKeep);
  params_[6] = new WiFiManagerParameter("mqtt_pass", "Contraseña del servidor", "", kPasswordMaxLen, kAttrPassword);
  params_[7] = new WiFiManagerParameter("farm_id", "Id de la finca", current.farm_id, kIdMaxLen, kAttrId);
  params_[8] = new WiFiManagerParameter("node_id", "Id de este nodo", current.node_id, kIdMaxLen, kAttrId);
  // Solo con cifrado (8883): el certificado de la CA del servidor, en PEM. No es
  // secreto, pero tampoco se muestra: un campo vacío conserva el guardado.
  params_[9] = new WiFiManagerParameter("mqtt_ca", "Certificado del servidor (solo con cifrado)", "",
                                        kCaCertMaxLen, kAttrKeep);

  wifi_manager_ = new WiFiManager();
  WiFiManager& wm = *wifi_manager_;
  for (WiFiManagerParameter* param : params_) wm.addParameter(param);

  // WiFiManager imprime los valores del formulario en su depuración; además se
  // compila con WM_NODEBUG (platformio.ini) para que ni exista ese código.
  wm.setDebugOutput(false);
  wm.setTitle("AvoNitor");
  std::vector<const char*> menu = {"wifi", "exit"};
  wm.setMenu(menu);
  wm.setShowInfoErase(false);
  wm.setShowInfoUpdate(false);
  wm.setWebServerCallback([this]() {
    for (const char* route : kBlockedRoutes) {
      wifi_manager_->server->on(route, HTTP_ANY, [this]() {
        wifi_manager_->server->send(404, "text/plain", "No disponible");
      });
    }
  });
  // Cierre a los 5 min contados desde que se abre, aunque haya alguien
  // conectado: el portal es abierto y no debe quedar disponible indefinidamente.
  wm.setConfigPortalTimeout(PORTAL_TIMEOUT_S);
  wm.setAPClientCheck(false);
  wm.setWebPortalClientCheck(false);
  wm.setConfigPortalBlocking(false);
  // Volver aunque la red Wi-Fi no conecte, para guardar el resto del formulario.
  wm.setBreakAfterConfig(true);
  wm.setSaveParamsCallback([this]() { saveForm(); });
  // Se llama cuando WiFiManager terminó de guardar la red (conecte o no): solo
  // entonces es seguro reiniciar sin perderla.
  wm.setSaveConfigCallback([this]() { save_finished_ = true; });

  char ap_name[24];
  portalApName(ap_name, sizeof(ap_name));
  Serial.printf("[config] portal abierto: conéctate a la red «%s» (se cierra en %lu min)\n", ap_name,
                static_cast<unsigned long>(PORTAL_TIMEOUT_S / 60));
  // Red abierta (sin contraseña) a propósito: ver provisioning.h y el README.
  wm.startConfigPortal(ap_name);
}

void Provisioning::saveForm() {
  const char* code = params_[1]->getValue();
  if (looksLikeConnectionCode(code)) {
    saveCode(code);
    return;
  }
  const PortalForm form = {params_[3]->getValue(), params_[4]->getValue(), params_[5]->getValue(),
                           params_[6]->getValue(), params_[7]->getValue(), params_[8]->getValue()};
  NodeConfig next = current_;
  const FormResult result = applyPortalForm(form, next);
  if (result != FormResult::Ok) {
    Serial.printf("[config] no se guardó el formulario: %s\n", formError(result));
    return;
  }
  commit(next, params_[9]->getValue());
}

void Provisioning::saveCode(const char* code) {
  // ~2,7 KB: en el heap y solo mientras se guarda, no en la pila de WiFiManager.
  ConnectionCode* decoded = new ConnectionCode();
  const CodeResult result = decodeConnectionCode(code, decoded);
  if (result != CodeResult::Ok) {
    delete decoded;
    Serial.printf("[config] no se guardó: el código de conexión no es válido (%s)\n",
                  result == CodeResult::TooLong ? "demasiado largo" : "incompleto o mal copiado");
    return;
  }
  NodeConfig next;
  const FormResult form_result = applyPortalForm(decoded->form, next);
  if (form_result != FormResult::Ok) {
    delete decoded;
    Serial.printf("[config] no se guardó el código de conexión: %s\n", formError(form_result));
    return;
  }
  if (usesTls(next) && decoded->ca_cert[0] == '\0') {
    delete decoded;
    Serial.println(F("[config] no se guardó: el código usa cifrado y no trae el certificado"));
    return;
  }
  commit(next, decoded->ca_cert);
  delete decoded;
}

void Provisioning::commit(const NodeConfig& next, const char* ca_input) {
  // El certificado se revisa antes de guardar nada: todo o nada.
  char* ca_cert = nullptr;
  if (ca_input != nullptr && ca_input[0] != '\0') {
    ca_cert = new char[kCaCertMaxLen + 1];
    if (!normalizeCaCert(ca_input, ca_cert, kCaCertMaxLen + 1)) {
      delete[] ca_cert;
      Serial.println(F("[config] no se guardó el formulario: el certificado no es un PEM válido"));
      return;
    }
  }
  if (!store(next)) {
    delete[] ca_cert;
    Serial.println(F("[config] ERROR: no se pudo escribir la configuración en la NVS"));
    return;
  }
  if (ca_cert != nullptr) {
    Preferences prefs;
    const bool ca_ok = prefs.begin(kNamespace, false) && prefs.putString(kKeyCaCert, ca_cert) == strlen(ca_cert);
    prefs.end();
    delete[] ca_cert;
    if (!ca_ok) {
      Serial.println(F("[config] ERROR: no se pudo escribir el certificado en la NVS"));
      return;
    }
  }
  current_ = next;
  form_saved_ = true;
  Serial.printf("[config] guardado: finca «%s», nodo «%s», cifrado %s\n", next.farm_id, next.node_id,
                usesTls(next) ? "sí" : "no");
}

void Provisioning::processPortal() {
  if (wifi_manager_ == nullptr) return;
  wifi_manager_->process();
  if (wifi_manager_->getConfigPortalActive() && !save_finished_) return;

  Serial.println(form_saved_ ? F("[config] configuración guardada; reiniciando")
                             : F("[config] portal cerrado; reiniciando con lo guardado"));
  Serial.flush();
  // Arrancar de cero deja el Wi-Fi solo en modo estación y libera el portal.
  ESP.restart();
}
