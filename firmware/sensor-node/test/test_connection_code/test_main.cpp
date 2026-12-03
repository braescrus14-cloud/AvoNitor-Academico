// Código de conexión: lo que arma la web (avonitor_core.domains.devices.connection)
// se lee igual en el nodo. Los códigos de estas pruebas salen de
// encode_connection_code con valores falsos (dominio .invalid).
#include <string.h>
#include <unity.h>

#include "net/connection_code.h"

namespace {
// encode_connection_code("broker.invalid", 8883, "nodo-01", "clave-falsa", "finca-uts",
//                        "nodo-01", "-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----")
constexpr const char* kTlsCode =
    "AVN1.YnJva2VyLmludmFsaWQKODg4Mwpub2RvLTAxCmNsYXZlLWZhbHNhCmZpbmNhLXV0cwpub2RvLTAxCi0tLS0t"
    "QkVHSU4gQ0VSVElGSUNBVEUtLS0tLQpBQUFBCi0tLS0tRU5EIENFUlRJRklDQVRFLS0tLS0";
// encode_connection_code("192.0.2.15", 1883, "", "", "finca-uts", "nodo-02", "")
constexpr const char* kLocalCode = "AVN1.MTkyLjAuMi4xNQoxODgzCgoKZmluY2EtdXRzCm5vZG8tMDIK";

ConnectionCode decoded;
}  // namespace

void setUp() { memset(&decoded, 0, sizeof(decoded)); }
void tearDown() {}

void test_reads_every_field_and_the_certificate() {
  TEST_ASSERT_EQUAL(static_cast<int>(CodeResult::Ok),
                    static_cast<int>(decodeConnectionCode(kTlsCode, &decoded)));
  TEST_ASSERT_EQUAL_STRING("broker.invalid", decoded.form.mqtt_host);
  TEST_ASSERT_EQUAL_STRING("8883", decoded.form.mqtt_port);
  TEST_ASSERT_EQUAL_STRING("nodo-01", decoded.form.mqtt_user);
  TEST_ASSERT_EQUAL_STRING("clave-falsa", decoded.form.mqtt_password);
  TEST_ASSERT_EQUAL_STRING("finca-uts", decoded.form.farm_id);
  TEST_ASSERT_EQUAL_STRING("nodo-01", decoded.form.node_id);
  TEST_ASSERT_EQUAL_STRING("-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----",
                           decoded.ca_cert);
}

void test_the_local_broker_comes_without_user_nor_certificate() {
  TEST_ASSERT_EQUAL(static_cast<int>(CodeResult::Ok),
                    static_cast<int>(decodeConnectionCode(kLocalCode, &decoded)));
  TEST_ASSERT_EQUAL_STRING("192.0.2.15", decoded.form.mqtt_host);
  TEST_ASSERT_EQUAL_STRING("", decoded.form.mqtt_user);
  TEST_ASSERT_EQUAL_STRING("nodo-02", decoded.form.node_id);
  TEST_ASSERT_EQUAL_STRING("", decoded.ca_cert);
}

void test_the_portal_applies_it_like_the_typed_form() {
  decodeConnectionCode(kLocalCode, &decoded);
  NodeConfig config;
  TEST_ASSERT_EQUAL(static_cast<int>(FormResult::Ok),
                    static_cast<int>(applyPortalForm(decoded.form, config)));
  TEST_ASSERT_EQUAL_UINT16(1883, config.mqtt_port);
  TEST_ASSERT_EQUAL_STRING("finca-uts", config.farm_id);
}

void test_spaces_line_breaks_and_the_standard_alphabet_are_accepted() {
  // El celular a veces parte el texto en líneas o agrega un espacio al pegar.
  char pasted[200] = "  AVN1.MTkyLjAuMi4x\nNQoxODgz CgoKZmluY2EtdXRzCm5vZG8tMDIK== ";
  TEST_ASSERT_EQUAL(static_cast<int>(CodeResult::Ok),
                    static_cast<int>(decodeConnectionCode(pasted, &decoded)));
  TEST_ASSERT_EQUAL_STRING("nodo-02", decoded.form.node_id);
}

void test_what_is_not_a_code_is_refused() {
  TEST_ASSERT_FALSE(looksLikeConnectionCode("broker.invalid"));
  TEST_ASSERT_EQUAL(static_cast<int>(CodeResult::BadPrefix),
                    static_cast<int>(decodeConnectionCode("AVN2.MTkyLjA", &decoded)));
  TEST_ASSERT_EQUAL(static_cast<int>(CodeResult::BadBase64),
                    static_cast<int>(decodeConnectionCode("AVN1.MTky*LjA", &decoded)));
  // "a\nb\nc" tiene 3 campos de 7.
  TEST_ASSERT_EQUAL(static_cast<int>(CodeResult::MissingFields),
                    static_cast<int>(decodeConnectionCode("AVN1.YQpiCmM", &decoded)));
  // Un NUL dentro (base64 de "a\0b") no corta los campos en silencio.
  TEST_ASSERT_EQUAL(static_cast<int>(CodeResult::BadBase64),
                    static_cast<int>(decodeConnectionCode("AVN1.YQBi", &decoded)));
}

void test_a_code_longer_than_the_buffer_is_refused() {
  static char huge[kConnectionCodeMaxLen + 64];
  strcpy(huge, kConnectionCodePrefix);
  memset(huge + strlen(kConnectionCodePrefix), 'Q', sizeof(huge) - strlen(kConnectionCodePrefix) - 1);
  huge[sizeof(huge) - 1] = '\0';
  TEST_ASSERT_EQUAL(static_cast<int>(CodeResult::TooLong),
                    static_cast<int>(decodeConnectionCode(huge, &decoded)));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_reads_every_field_and_the_certificate);
  RUN_TEST(test_the_local_broker_comes_without_user_nor_certificate);
  RUN_TEST(test_the_portal_applies_it_like_the_typed_form);
  RUN_TEST(test_spaces_line_breaks_and_the_standard_alphabet_are_accepted);
  RUN_TEST(test_what_is_not_a_code_is_refused);
  RUN_TEST(test_a_code_longer_than_the_buffer_is_refused);
  return UNITY_END();
}
