// Formulario del portal: ids con la forma del contrato, puerto válido, todo o
// nada, y un campo vacío que conserva lo guardado (la contraseña no se muestra).
#include <string.h>
#include <unity.h>

#include "net/node_config.h"

namespace {
// Valores falsos a propósito: dominio .invalid y red de documentación 192.0.2.0/24.
NodeConfig savedConfig() {
  NodeConfig config;
  strcpy(config.mqtt_host, "broker.invalid");
  config.mqtt_port = 1883;
  strcpy(config.mqtt_user, "usuario-prueba");
  strcpy(config.mqtt_password, "clave-prueba");
  strcpy(config.farm_id, "finca-prueba");
  strcpy(config.node_id, "nodo-prueba");
  return config;
}

PortalForm emptyForm() { return PortalForm{"", "", "", "", "", ""}; }
}  // namespace

void setUp() {}
void tearDown() {}

void test_normalizes_what_a_person_types() {
  char out[kIdMaxLen + 1];
  TEST_ASSERT_TRUE(normalizeId("  Finca UTS_Norte ", out, sizeof(out)));
  TEST_ASSERT_EQUAL_STRING("finca-uts-norte", out);
}

void test_normalize_refuses_to_truncate() {
  char out[8];
  TEST_ASSERT_FALSE(normalizeId("finca-demasiado-larga", out, sizeof(out)));
}

void test_valid_ids_follow_the_contract_pattern() {
  TEST_ASSERT_TRUE(isValidId("nodo-01"));
  TEST_ASSERT_TRUE(isValidId("abc"));
  TEST_ASSERT_FALSE(isValidId("ab"));                                         // < 3
  TEST_ASSERT_FALSE(isValidId("a234567890123456789012345678901234567890x"));  // 41
  TEST_ASSERT_FALSE(isValidId("Nodo-01"));
  TEST_ASSERT_FALSE(isValidId("nodo/01"));  // Rompería el tópico MQTT.
  TEST_ASSERT_FALSE(isValidId("nodo+"));    // Comodín de MQTT.
  TEST_ASSERT_FALSE(isValidId(nullptr));
}

void test_parse_port() {
  TEST_ASSERT_EQUAL_UINT16(1883, parsePort("1883"));
  TEST_ASSERT_EQUAL_UINT16(65535, parsePort("65535"));
  TEST_ASSERT_EQUAL_UINT16(0, parsePort("0"));
  TEST_ASSERT_EQUAL_UINT16(0, parsePort("65536"));
  TEST_ASSERT_EQUAL_UINT16(0, parsePort("18a3"));
  TEST_ASSERT_EQUAL_UINT16(0, parsePort("-1"));
  TEST_ASSERT_EQUAL_UINT16(0, parsePort(""));
}

void test_first_boot_config_is_incomplete() {
  NodeConfig empty;
  TEST_ASSERT_FALSE(isComplete(empty));
  TEST_ASSERT_TRUE(isComplete(savedConfig()));
}

void test_tls_only_on_port_8883() {
  NodeConfig config = savedConfig();
  TEST_ASSERT_FALSE(usesTls(config));
  config.mqtt_port = 8883;
  TEST_ASSERT_TRUE(usesTls(config));
}

void test_empty_fields_keep_the_saved_values() {
  NodeConfig config = savedConfig();
  TEST_ASSERT_EQUAL(FormResult::Ok, applyPortalForm(emptyForm(), config));
  TEST_ASSERT_EQUAL_STRING("clave-prueba", config.mqtt_password);
  TEST_ASSERT_EQUAL_STRING("broker.invalid", config.mqtt_host);
  TEST_ASSERT_EQUAL_UINT16(1883, config.mqtt_port);
}

void test_first_boot_form_fills_everything() {
  NodeConfig config;
  const PortalForm form = {"192.0.2.10", "8883", "usuario-prueba", "clave-prueba", "Finca Prueba", "Nodo 01"};
  TEST_ASSERT_EQUAL(FormResult::Ok, applyPortalForm(form, config));
  TEST_ASSERT_EQUAL_STRING("finca-prueba", config.farm_id);
  TEST_ASSERT_EQUAL_STRING("nodo-01", config.node_id);
  TEST_ASSERT_EQUAL_UINT16(8883, config.mqtt_port);
  TEST_ASSERT_TRUE(isComplete(config));
}

void test_invalid_field_changes_nothing() {
  NodeConfig config = savedConfig();
  PortalForm form = emptyForm();
  form.mqtt_password = "clave-nueva";
  form.node_id = "nodo/01";
  TEST_ASSERT_EQUAL(FormResult::InvalidNodeId, applyPortalForm(form, config));
  TEST_ASSERT_EQUAL_STRING("clave-prueba", config.mqtt_password);
  TEST_ASSERT_EQUAL_STRING("nodo-prueba", config.node_id);
}

void test_rejects_bad_port_and_host() {
  NodeConfig config = savedConfig();
  PortalForm form = emptyForm();
  form.mqtt_port = "99999";
  TEST_ASSERT_EQUAL(FormResult::InvalidPort, applyPortalForm(form, config));
  form = emptyForm();
  form.mqtt_host = "broker invalido";
  TEST_ASSERT_EQUAL(FormResult::InvalidHost, applyPortalForm(form, config));
}

void test_too_long_password_is_rejected_not_truncated() {
  NodeConfig config = savedConfig();
  char long_password[kPasswordMaxLen + 2];
  memset(long_password, 'x', sizeof(long_password) - 1);
  long_password[sizeof(long_password) - 1] = '\0';
  PortalForm form = emptyForm();
  form.mqtt_password = long_password;
  TEST_ASSERT_EQUAL(FormResult::TooLong, applyPortalForm(form, config));
  TEST_ASSERT_EQUAL_STRING("clave-prueba", config.mqtt_password);
}

// Un certificado de mentira con forma válida: 64 + 8 caracteres de base64.
constexpr const char* kCanonicalPem =
    "-----BEGIN CERTIFICATE-----\n"
    "TUlJQkl6Q0J5cUFEQWdFQ0FoUmZha2VGYWtlRmFrZUZha2VGYWtlRmFrZUZha2Uw\n"
    "Q0FBQUFB\n"
    "-----END CERTIFICATE-----\n";

void test_a_canonical_certificate_stays_the_same() {
  char out[kCaCertMaxLen + 1];
  TEST_ASSERT_TRUE(normalizeCaCert(kCanonicalPem, out, sizeof(out)));
  TEST_ASSERT_EQUAL_STRING(kCanonicalPem, out);
}

void test_a_certificate_pasted_in_one_line_is_rebuilt() {
  // El campo del portal es de una línea: los saltos llegan como espacios.
  const char* pasted =
      "  -----BEGIN CERTIFICATE----- TUlJQkl6Q0J5cUFEQWdFQ0FoUmZha2VGYWtlRmFr "
      "ZUZha2VGYWtlRmFrZUZha2UwQ0FBQUFB -----END CERTIFICATE----- ";
  char out[kCaCertMaxLen + 1];
  TEST_ASSERT_TRUE(normalizeCaCert(pasted, out, sizeof(out)));
  TEST_ASSERT_EQUAL_STRING(kCanonicalPem, out);
}

void test_rejects_what_is_not_a_certificate() {
  char out[kCaCertMaxLen + 1];
  TEST_ASSERT_FALSE(normalizeCaCert("clave-prueba", out, sizeof(out)));
  TEST_ASSERT_EQUAL_STRING("", out);
  TEST_ASSERT_FALSE(normalizeCaCert("-----BEGIN CERTIFICATE----- QUFB", out, sizeof(out)));
  TEST_ASSERT_FALSE(normalizeCaCert("-----BEGIN CERTIFICATE----- QUF<script> -----END CERTIFICATE-----",
                                    out, sizeof(out)));
  TEST_ASSERT_FALSE(normalizeCaCert("-----BEGIN CERTIFICATE----- QUF -----END CERTIFICATE-----", out,
                                    sizeof(out)));
  TEST_ASSERT_FALSE(normalizeCaCert("-----BEGIN CERTIFICATE----- -----END CERTIFICATE-----", out,
                                    sizeof(out)));
  TEST_ASSERT_FALSE(normalizeCaCert(nullptr, out, sizeof(out)));
}

void test_a_certificate_that_does_not_fit_is_rejected_not_truncated() {
  char out[40];
  TEST_ASSERT_FALSE(normalizeCaCert(kCanonicalPem, out, sizeof(out)));
  TEST_ASSERT_EQUAL_STRING("", out);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_normalizes_what_a_person_types);
  RUN_TEST(test_normalize_refuses_to_truncate);
  RUN_TEST(test_valid_ids_follow_the_contract_pattern);
  RUN_TEST(test_parse_port);
  RUN_TEST(test_first_boot_config_is_incomplete);
  RUN_TEST(test_tls_only_on_port_8883);
  RUN_TEST(test_empty_fields_keep_the_saved_values);
  RUN_TEST(test_first_boot_form_fills_everything);
  RUN_TEST(test_invalid_field_changes_nothing);
  RUN_TEST(test_rejects_bad_port_and_host);
  RUN_TEST(test_too_long_password_is_rejected_not_truncated);
  RUN_TEST(test_a_canonical_certificate_stays_the_same);
  RUN_TEST(test_a_certificate_pasted_in_one_line_is_rebuilt);
  RUN_TEST(test_rejects_what_is_not_a_certificate);
  RUN_TEST(test_a_certificate_that_does_not_fit_is_rejected_not_truncated);
  return UNITY_END();
}
