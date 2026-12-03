// Cola de lecturas sin conexión (RNF-13): guarda hasta 120 y, llena, pierde la
// más vieja; la hora de cada lectura se calcula al publicarla.
#include <unity.h>

#include "net/telemetry_buffer.h"

void setUp() {}
void tearDown() {}

namespace {

QueuedReading readingWithSeq(uint32_t seq) {
  QueuedReading item{};
  item.taken_ms = seq * 60000UL;
  item.reading.seq = seq;
  return item;
}

}  // namespace

void test_empty_queue_has_no_front() {
  TelemetryBuffer queue;
  TEST_ASSERT_TRUE(queue.empty());
  TEST_ASSERT_NULL(queue.front());
  queue.pop();  // No debe romper nada con la cola vacía.
  TEST_ASSERT_EQUAL(0, queue.size());
}

void test_readings_come_out_oldest_first() {
  TelemetryBuffer queue;
  for (uint32_t seq = 0; seq < 3; ++seq) TEST_ASSERT_TRUE(queue.push(readingWithSeq(seq)));
  for (uint32_t seq = 0; seq < 3; ++seq) {
    TEST_ASSERT_EQUAL_UINT32(seq, queue.front()->reading.seq);
    queue.pop();
  }
  TEST_ASSERT_TRUE(queue.empty());
}

void test_full_queue_keeps_the_120_newest() {
  TelemetryBuffer queue;
  const uint32_t total = TelemetryBuffer::kCapacity + 5;
  for (uint32_t seq = 0; seq < total; ++seq) {
    const bool kept_all = queue.push(readingWithSeq(seq));
    TEST_ASSERT_EQUAL(seq < TelemetryBuffer::kCapacity, kept_all);
  }
  TEST_ASSERT_EQUAL(120, queue.size());
  // Se perdieron las 5 más viejas (seq 0-4): el salto en seq lo delata.
  TEST_ASSERT_EQUAL_UINT32(5, queue.front()->reading.seq);
  uint32_t last_seq = 0;
  while (!queue.empty()) {
    last_seq = queue.front()->reading.seq;
    queue.pop();
  }
  TEST_ASSERT_EQUAL_UINT32(total - 1, last_seq);
}

void test_reading_epoch_subtracts_its_age() {
  // Medida hace 90 s: su hora es 90 s antes de ahora.
  TEST_ASSERT_EQUAL_UINT32(1795532555UL, readingEpochS(1795532645UL, 200000UL, 110000UL));
}

void test_reading_epoch_survives_millis_rollover() {
  // Medida 10 s antes de que millis() diera la vuelta, publicada 5 s después.
  TEST_ASSERT_EQUAL_UINT32(1795532630UL,
                           readingEpochS(1795532645UL, 5000UL, 0xFFFFFFFFUL - 9999UL));
}

void test_a_retry_keeps_the_time_of_the_first_attempt() {
  // El 25-11 un reintento salió con el ts 2 s corrido y se guardó dos veces.
  TelemetryBuffer queue;
  queue.push(readingWithSeq(101));
  const uint32_t first = queue.frontEpochS(1795532645UL, 200000UL);
  // 8 s después, con el reloj corregido 2 s por el NTP.
  TEST_ASSERT_EQUAL_UINT32(first, queue.frontEpochS(1795532655UL, 208000UL));
  queue.pop();
  TEST_ASSERT_EQUAL_UINT32(0, queue.frontEpochS(1795532655UL, 208000UL));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_empty_queue_has_no_front);
  RUN_TEST(test_a_retry_keeps_the_time_of_the_first_attempt);
  RUN_TEST(test_readings_come_out_oldest_first);
  RUN_TEST(test_full_queue_keeps_the_120_newest);
  RUN_TEST(test_reading_epoch_subtracts_its_age);
  RUN_TEST(test_reading_epoch_survives_millis_rollover);
  return UNITY_END();
}
