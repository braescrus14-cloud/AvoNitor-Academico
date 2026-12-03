#include "node_config.h"

#include <ctype.h>
#include <stdlib.h>
#include <string.h>

#include "defaults.h"

namespace {

bool isBlank(const char* text) { return text == nullptr || text[0] == '\0'; }

bool copyChecked(const char* source, char* out, size_t out_size) {
  const size_t len = strlen(source);
  if (len >= out_size) return false;
  memcpy(out, source, len + 1);
  return true;
}

// Host: nombre o IP sin espacios ni caracteres de control.
bool isValidHost(const char* host) {
  const size_t len = strlen(host);
  if (len == 0 || len > kHostMaxLen) return false;
  for (size_t i = 0; i < len; ++i) {
    const unsigned char c = static_cast<unsigned char>(host[i]);
    if (!(isalnum(c) || c == '.' || c == '-' || c == ':')) return false;
  }
  return true;
}

constexpr const char* kPemBegin = "-----BEGIN CERTIFICATE-----";
constexpr const char* kPemEnd = "-----END CERTIFICATE-----";
constexpr size_t kPemLineLen = 64;

bool isBase64(char c) {
  return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '+' ||
         c == '/' || c == '=';
}

bool isSpace(char c) { return c == ' ' || c == '\n' || c == '\r' || c == '\t'; }

// Añade `text` (y un salto de línea) en `out` desde `*used`. false si no cabe.
bool appendLine(const char* text, size_t len, char* out, size_t out_size, size_t* used) {
  if (*used + len + 2 > out_size) return false;  // + salto de línea + terminador
  memcpy(out + *used, text, len);
  *used += len;
  out[(*used)++] = '\n';
  out[*used] = '\0';
  return true;
}

}  // namespace

bool normalizeCaCert(const char* input, char* out, size_t out_size) {
  if (out == nullptr || out_size == 0) return false;
  out[0] = '\0';
  if (input == nullptr) return false;
  const char* begin = strstr(input, kPemBegin);
  if (begin == nullptr) return false;
  const char* body = begin + strlen(kPemBegin);
  const char* end = strstr(body, kPemEnd);
  if (end == nullptr) return false;

  size_t used = 0;
  if (!appendLine(kPemBegin, strlen(kPemBegin), out, out_size, &used)) return false;
  char line[kPemLineLen];
  size_t line_len = 0;
  size_t body_len = 0;
  for (const char* c = body; c < end; ++c) {
    if (isSpace(*c)) continue;
    if (!isBase64(*c)) {
      out[0] = '\0';
      return false;
    }
    line[line_len++] = *c;
    ++body_len;
    if (line_len == kPemLineLen) {
      if (!appendLine(line, line_len, out, out_size, &used)) {
        out[0] = '\0';
        return false;
      }
      line_len = 0;
    }
  }
  // Base64 válido: cuerpo no vacío y múltiplo de 4.
  const bool ok = body_len > 0 && body_len % 4 == 0 &&
                  (line_len == 0 || appendLine(line, line_len, out, out_size, &used)) &&
                  appendLine(kPemEnd, strlen(kPemEnd), out, out_size, &used);
  if (!ok) out[0] = '\0';
  return ok;
}

bool normalizeId(const char* input, char* out, size_t out_size) {
  if (input == nullptr || out == nullptr || out_size == 0) return false;
  const char* start = input;
  while (*start == ' ') ++start;
  size_t len = strlen(start);
  while (len > 0 && start[len - 1] == ' ') --len;
  if (len >= out_size) return false;
  for (size_t i = 0; i < len; ++i) {
    const char c = start[i];
    out[i] = (c == ' ' || c == '_') ? '-' : static_cast<char>(tolower(static_cast<unsigned char>(c)));
  }
  out[len] = '\0';
  return true;
}

bool isValidId(const char* id) {
  if (id == nullptr) return false;
  const size_t len = strlen(id);
  if (len < kIdMinLen || len > kIdMaxLen) return false;
  for (size_t i = 0; i < len; ++i) {
    const char c = id[i];
    if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-')) return false;
  }
  return true;
}

uint16_t parsePort(const char* text) {
  if (isBlank(text)) return 0;
  char* end = nullptr;
  const long value = strtol(text, &end, 10);
  if (*end != '\0' || value < 1 || value > 65535) return 0;
  return static_cast<uint16_t>(value);
}

bool isComplete(const NodeConfig& config) {
  return isValidHost(config.mqtt_host) && config.mqtt_port != 0 && isValidId(config.farm_id) &&
         isValidId(config.node_id);
}

bool usesTls(const NodeConfig& config) { return config.mqtt_port == MQTT_TLS_PORT; }

FormResult applyPortalForm(const PortalForm& form, NodeConfig& config) {
  NodeConfig next = config;

  if (!isBlank(form.mqtt_host)) {
    if (!copyChecked(form.mqtt_host, next.mqtt_host, sizeof(next.mqtt_host))) return FormResult::TooLong;
    if (!isValidHost(next.mqtt_host)) return FormResult::InvalidHost;
  }
  if (!isBlank(form.mqtt_port)) {
    next.mqtt_port = parsePort(form.mqtt_port);
    if (next.mqtt_port == 0) return FormResult::InvalidPort;
  }
  if (!isBlank(form.mqtt_user) &&
      !copyChecked(form.mqtt_user, next.mqtt_user, sizeof(next.mqtt_user))) {
    return FormResult::TooLong;
  }
  if (!isBlank(form.mqtt_password) &&
      !copyChecked(form.mqtt_password, next.mqtt_password, sizeof(next.mqtt_password))) {
    return FormResult::TooLong;
  }
  if (!isBlank(form.farm_id)) {
    if (!normalizeId(form.farm_id, next.farm_id, sizeof(next.farm_id))) return FormResult::TooLong;
    if (!isValidId(next.farm_id)) return FormResult::InvalidFarmId;
  }
  if (!isBlank(form.node_id)) {
    if (!normalizeId(form.node_id, next.node_id, sizeof(next.node_id))) return FormResult::TooLong;
    if (!isValidId(next.node_id)) return FormResult::InvalidNodeId;
  }

  config = next;
  return FormResult::Ok;
}
