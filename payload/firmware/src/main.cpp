/**
 * AirTUM — Sensor Payload Firmware
 * Hardware: Seeed XIAO ESP32-S3
 *
 * Reads air quality sensors at 1 Hz and forwards data to the
 * ArduPlane flight controller as MAVLink NAMED_VALUE_FLOAT messages.
 *
 * Wiring:
 *   I²C  SDA = GPIO8, SCL = GPIO9  (SCD41, BME688, SGP41)
 *   UART SPS30 TX → GPIO44 (RX1), SPS30 RX → GPIO43 (TX1)
 *   MAVLink out → Serial0 (USB / GPIO1 TX) at 115200 to FC UART2
 */

#include <Arduino.h>
#include <Wire.h>

// Sensor libraries
#include <SensirionI2CScd4x.h>
#include <SensirionI2CSgp41.h>
#include <bsec2.h>          // Bosch BME688 + BSEC2
#include <sps30.h>          // Sensirion SPS30

// MAVLink (dialect: common)
#define MAVLINK_USE_CONVENIENCE_FUNCTIONS
#include <mavlink.h>

// ── Pin / UART config ──────────────────────────────────────────────────────
#define I2C_SDA       8
#define I2C_SCL       9
#define SPS30_SERIAL  Serial1   // GPIO43/44
#define FC_SERIAL     Serial0   // to FC UART2

// ── Sensor objects ─────────────────────────────────────────────────────────
SensirionI2CScd4x scd41;
SensirionI2CSgp41 sgp41;
Bsec2             bme688;
SPS30             sps30;

// ── Measurement data ───────────────────────────────────────────────────────
struct SensorData {
    float pm1_0, pm2_5, pm4_0, pm10;
    float co2, temp_c, rh_pct;
    float pressure_hpa, voc_idx, nox_idx;
    bool  valid = false;
} data;

// ── MAVLink helpers ────────────────────────────────────────────────────────
static uint8_t  mav_buf[MAVLINK_MAX_PACKET_LEN];
static uint8_t  mav_sys_id  = 1;   // match FC system ID
static uint8_t  mav_comp_id = MAV_COMP_ID_ONBOARD_COMPUTER;

void mavlink_send_named_float(const char* name, float value) {
    mavlink_message_t msg;
    mavlink_msg_named_value_float_pack(
        mav_sys_id, mav_comp_id, &msg,
        millis(), name, value);
    uint16_t len = mavlink_msg_to_send_buffer(mav_buf, &msg);
    FC_SERIAL.write(mav_buf, len);
}

void mavlink_send_heartbeat() {
    mavlink_message_t msg;
    mavlink_msg_heartbeat_pack(
        mav_sys_id, mav_comp_id, &msg,
        MAV_TYPE_ONBOARD_CONTROLLER,
        MAV_AUTOPILOT_INVALID,
        0, 0, MAV_STATE_ACTIVE);
    uint16_t len = mavlink_msg_to_send_buffer(mav_buf, &msg);
    FC_SERIAL.write(mav_buf, len);
}

// ── Setup ──────────────────────────────────────────────────────────────────
void setup() {
    FC_SERIAL.begin(115200);
    Wire.begin(I2C_SDA, I2C_SCL);
    SPS30_SERIAL.begin(115200, SERIAL_8N1, 44, 43); // RX=44, TX=43

    // SPS30
    sps30.begin(&SPS30_SERIAL);
    sps30.start();

    // SCD41
    scd41.begin(Wire);
    scd41.stopPeriodicMeasurement();
    scd41.startPeriodicMeasurement();

    // BME688 (BSEC2 — VOC index output)
    bsec_virtual_sensor_t bsec_outputs[] = {
        BSEC_OUTPUT_IAQ,
        BSEC_OUTPUT_SENSOR_HEAT_COMPENSATED_TEMPERATURE,
        BSEC_OUTPUT_SENSOR_HEAT_COMPENSATED_HUMIDITY,
        BSEC_OUTPUT_RAW_PRESSURE,
    };
    bme688.begin(BME68X_I2C_ADDR_LOW, Wire);
    bme688.updateSubscription(bsec_outputs, 4, BSEC_SAMPLE_RATE_LP);

    // SGP41 — run conditioning for 10 s on first boot
    uint16_t conditioning_s = 10;
    sgp41.begin(Wire);
    for (uint16_t i = 0; i < conditioning_s; i++) {
        uint16_t sraw_voc, sraw_nox;
        sgp41.executeConditioning(0x8000, 0x8000, sraw_voc);
        delay(1000);
    }
}

// ── Main loop (1 Hz) ───────────────────────────────────────────────────────
void loop() {
    static uint32_t last_ms = 0;
    if (millis() - last_ms < 1000) return;
    last_ms = millis();

    // --- SPS30 ---
    struct sps_values sps;
    if (sps30.read(&sps) == SPS30_ERR_OK) {
        data.pm1_0 = sps.mc_1p0;
        data.pm2_5 = sps.mc_2p5;
        data.pm4_0 = sps.mc_4p0;
        data.pm10  = sps.mc_10p0;
    }

    // --- SCD41 ---
    uint16_t co2_raw;
    float temp_raw, rh_raw;
    if (scd41.readMeasurement(co2_raw, temp_raw, rh_raw) == 0) {
        data.co2    = (float)co2_raw;
        data.temp_c = temp_raw;
        data.rh_pct = rh_raw;
    }

    // --- BME688 (BSEC2) ---
    if (bme688.run()) {
        data.pressure_hpa = bme688.data.pressure / 100.0f;
        data.voc_idx      = bme688.data.iaq;
    }

    // --- SGP41 ---
    uint16_t sraw_voc, sraw_nox;
    if (sgp41.measureRawSignals(0x8000, 0x8000, sraw_voc, sraw_nox) == 0) {
        // Convert raw to index (0–500) — simplified linear mapping
        data.nox_idx = (float)sraw_nox / 131.0f;
    }

    // --- Send MAVLink ---
    mavlink_send_named_float("PM1_0",    data.pm1_0);
    mavlink_send_named_float("PM2_5",    data.pm2_5);
    mavlink_send_named_float("PM10",     data.pm10);
    mavlink_send_named_float("CO2_PPM",  data.co2);
    mavlink_send_named_float("TEMP_C",   data.temp_c);
    mavlink_send_named_float("RH_PCT",   data.rh_pct);
    mavlink_send_named_float("PRESSURE", data.pressure_hpa);
    mavlink_send_named_float("VOC_IDX",  data.voc_idx);
    mavlink_send_named_float("NOX_IDX",  data.nox_idx);
    mavlink_send_heartbeat();
}
