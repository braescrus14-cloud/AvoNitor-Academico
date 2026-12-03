// Código de conexión (ADR 0014): todo lo que pide el portal en un solo texto que
// la web de AvoNitor arma para cada nodo (Sistema › Fincas y nodos › Conectar).
// Lógica pura, sin Arduino, para probarla en el PC (env native).
//
// Formato «AVN1.» + base64url sin relleno de estos campos separados por «\n»:
//   servidor, puerto, usuario, contraseña, id de la finca, id del nodo, PEM de la CA
// El PEM va al final porque es lo único que puede traer saltos de línea; vacío
// sin TLS. Lo arma `avonitor_core.domains.devices.connection`.
#pragma once

#include <stddef.h>

#include "node_config.h"

constexpr const char* kConnectionCodePrefix = "AVN1.";
// Texto decodificado más largo: los campos de node_config.h, el puerto (5), el
// PEM (kCaCertMaxLen) y los 6 saltos de línea, con margen.
constexpr size_t kConnectionCodeTextMaxLen =
    kHostMaxLen + 5 + kUserMaxLen + kPasswordMaxLen + 2 * kIdMaxLen + kCaCertMaxLen + 16;
// Lo que puede medir el código pegado: base64 (4 caracteres por cada 3 bytes) y el prefijo.
constexpr size_t kConnectionCodeMaxLen = (kConnectionCodeTextMaxLen + 2) / 3 * 4 + 8;

enum class CodeResult { Ok, BadPrefix, BadBase64, MissingFields, TooLong };

// Campos del código ya separados. Apuntan dentro de `text`, que es de quien lo
// decodificó: mide ~2,7 KB, así que se crea en el heap y solo mientras se guarda.
struct ConnectionCode {
  char text[kConnectionCodeTextMaxLen + 1];
  PortalForm form;
  const char* ca_cert;
};

// Decodifica `code` en `out`. Acepta el código con espacios o saltos de línea en
// medio (los agrega a veces el portapapeles del celular) y también el alfabeto
// base64 normal (+ y /). No revisa los valores: eso lo hace applyPortalForm.
CodeResult decodeConnectionCode(const char* code, ConnectionCode* out);

// true si `text` (lo que pegó la persona) empieza con el prefijo del código.
bool looksLikeConnectionCode(const char* text);
