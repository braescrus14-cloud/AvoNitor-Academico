// Configuración del nodo que llena una persona en el portal, y sus reglas, sin
// hardware (se prueban en el PC). Los valores reales viven solo en la NVS del
// nodo: nunca en el código, el repositorio ni el monitor serie.
#pragma once

#include <stddef.h>
#include <stdint.h>

// Tamaños con el terminador incluido. Los ids siguen `^[a-z0-9-]{3,40}$`
// (node_id de contracts/schemas/telemetry.v2.json; farm_id usa la misma forma,
// contracts/mqtt-topics.md).
constexpr size_t kIdMinLen = 3;
constexpr size_t kIdMaxLen = 40;
constexpr size_t kHostMaxLen = 64;
constexpr size_t kUserMaxLen = 64;
constexpr size_t kPasswordMaxLen = 64;
// Certificado de la CA del broker en PEM (ADR 0011). Los de las CA públicas que usan los
// brokers gestionados miden de 1,2 a 2 KB; con 2400 cabe cualquiera de ellos con margen.
constexpr size_t kCaCertMaxLen = 2400;

struct NodeConfig {
  char mqtt_host[kHostMaxLen + 1] = "";
  uint16_t mqtt_port = 0;
  char mqtt_user[kUserMaxLen + 1] = "";
  char mqtt_password[kPasswordMaxLen + 1] = "";
  char farm_id[kIdMaxLen + 1] = "";
  char node_id[kIdMaxLen + 1] = "";
};

// Pasa lo que escribió la persona a la forma de los ids: minúsculas, espacios y
// guiones bajos como guiones, sin espacios a los lados («Finca UTS» → «finca-uts»).
// Devuelve false si no cabe en `out` (no recorta en silencio).
bool normalizeId(const char* input, char* out, size_t out_size);

// true si `id` cumple `^[a-z0-9-]{3,40}$`.
bool isValidId(const char* id);

// Puerto TCP en texto («1883») → número. Devuelve 0 si no es un puerto válido.
uint16_t parsePort(const char* text);

// Lo mínimo para intentar conectarse: host, puerto e ids válidos. El usuario y
// la contraseña del broker pueden ir vacíos (broker local sin autenticación).
bool isComplete(const NodeConfig& config);

// TLS se activa con el puerto 8883 (MQTT sobre TLS).
bool usesTls(const NodeConfig& config);

// Lleva a su forma canónica el PEM de UN certificado tal como lo pega una persona en
// el campo del portal, que es de una sola línea: los saltos de línea llegan como
// espacios o desaparecen. Escribe en `out` la cabecera, el cuerpo en líneas de 64
// caracteres y el pie, cada uno terminado en salto de línea. Devuelve false si no es
// un certificado PEM (sin cabecera o pie, o con caracteres fuera de base64) o si no
// cabe en `out`; en ese caso `out` queda vacío.
bool normalizeCaCert(const char* input, char* out, size_t out_size);

// Resultado de aplicar el formulario del portal sobre lo guardado.
enum class FormResult : uint8_t { Ok, InvalidHost, InvalidPort, InvalidFarmId, InvalidNodeId, TooLong };

// Campos tal como llegan del formulario. Un campo VACÍO conserva el valor
// guardado: así el formulario no tiene que mostrar (y filtrar) la contraseña ni
// los datos del broker para cambiar solo el Wi-Fi.
struct PortalForm {
  const char* mqtt_host;
  const char* mqtt_port;
  const char* mqtt_user;
  const char* mqtt_password;
  const char* farm_id;
  const char* node_id;
};

// Aplica el formulario sobre `config`. Si algún campo no es válido, devuelve el
// error y `config` queda igual que antes (todo o nada).
FormResult applyPortalForm(const PortalForm& form, NodeConfig& config);
