#include "connection_code.h"

#include <stdint.h>
#include <string.h>

namespace {

constexpr size_t kFieldCount = 6;

// Valor de un carácter base64 (los dos alfabetos), -2 si se ignora (espacio) o
// -1 si no es válido.
int base64Value(char c) {
  if (c >= 'A' && c <= 'Z') return c - 'A';
  if (c >= 'a' && c <= 'z') return c - 'a' + 26;
  if (c >= '0' && c <= '9') return c - '0' + 52;
  if (c == '-' || c == '+') return 62;
  if (c == '_' || c == '/') return 63;
  if (c == ' ' || c == '\n' || c == '\r' || c == '\t' || c == '=') return -2;
  return -1;
}

}  // namespace

bool looksLikeConnectionCode(const char* text) {
  if (text == nullptr) return false;
  while (*text == ' ' || *text == '\n' || *text == '\r' || *text == '\t') ++text;
  return strncmp(text, kConnectionCodePrefix, strlen(kConnectionCodePrefix)) == 0;
}

CodeResult decodeConnectionCode(const char* code, ConnectionCode* out) {
  out->text[0] = '\0';
  if (!looksLikeConnectionCode(code)) return CodeResult::BadPrefix;
  while (*code != 'A') ++code;  // Salta los espacios iniciales: el prefijo empieza con A.
  code += strlen(kConnectionCodePrefix);

  size_t used = 0;
  uint32_t buffer = 0;
  int bits = 0;
  for (const char* c = code; *c != '\0'; ++c) {
    const int value = base64Value(*c);
    if (value == -2) continue;
    if (value < 0) return CodeResult::BadBase64;
    buffer = (buffer << 6) | static_cast<uint32_t>(value);
    bits += 6;
    if (bits >= 8) {
      bits -= 8;
      if (used >= kConnectionCodeTextMaxLen) return CodeResult::TooLong;
      const char byte = static_cast<char>((buffer >> bits) & 0xFF);
      // Un NUL cortaría los campos sin aviso: no es un código de AvoNitor.
      if (byte == '\0') return CodeResult::BadBase64;
      out->text[used++] = byte;
    }
  }
  out->text[used] = '\0';

  // Corta los 6 primeros campos en su «\n»; lo que queda es el PEM.
  const char* fields[kFieldCount] = {};
  char* cursor = out->text;
  for (size_t i = 0; i < kFieldCount; ++i) {
    char* newline = strchr(cursor, '\n');
    if (newline == nullptr) return CodeResult::MissingFields;
    *newline = '\0';
    fields[i] = cursor;
    cursor = newline + 1;
  }
  out->form = PortalForm{fields[0], fields[1], fields[2], fields[3], fields[4], fields[5]};
  out->ca_cert = cursor;
  return CodeResult::Ok;
}
