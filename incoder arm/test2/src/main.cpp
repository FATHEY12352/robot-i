#include <Arduino.h>
#include <Wire.h>

#define I2C_SDA 6
#define I2C_SCL 7
#define MUX_ADDR 0x70

#define AS5600_ADDR    0x36
#define ANGLE_FILT_REG 0x0E  // Filtered 12-bit angle register (0..4095)

#define NUM_SENSORS 6
int32_t lastRaw[NUM_SENSORS] = {-1, -1, -1, -1, -1, -1};

bool selectMuxChannel(uint8_t ch) {
  Wire.beginTransmission(MUX_ADDR);
  Wire.write(1 << ch);
  return (Wire.endTransmission() == 0);
}

int32_t readSensorRaw(uint8_t ch) {
  if (!selectMuxChannel(ch)) return -1;

  Wire.beginTransmission(AS5600_ADDR);
  Wire.write(ANGLE_FILT_REG);
  if (Wire.endTransmission(false) != 0) return -1;

  Wire.requestFrom((uint8_t)AS5600_ADDR, (uint8_t)2);
  if (Wire.available() == 2) {
    uint16_t hi = Wire.read();
    uint16_t lo = Wire.read();
    int32_t val = ((hi & 0x0F) << 8) | lo; // 0 .. 4095

    if (lastRaw[ch] >= 0) {
      int32_t diff = abs(val - lastRaw[ch]);
      // Reject single-packet I2C bit glitches away from 0/4095 wrap-around
      if (diff > 1500 && diff < 2600) {
        return lastRaw[ch];
      }
    }
    lastRaw[ch] = val;
    return val;
  }
  return -1;
}

void setup() {
  Serial.begin(115200);
  delay(1200);

  Wire.begin(I2C_SDA, I2C_SCL);
  Wire.setClock(200000);
  Wire.setTimeOut(20);

  for (uint8_t i = 0; i < NUM_SENSORS; i++) {
    lastRaw[i] = readSensorRaw(i);
  }
}

void loop() {
  int32_t s[NUM_SENSORS];
  for (uint8_t i = 0; i < NUM_SENSORS; i++) {
    s[i] = readSensorRaw(i);
  }

  Serial.printf("S:%ld,%ld,%ld,%ld,%ld,%ld\n", s[0], s[1], s[2], s[3], s[4], s[5]);
  delay(10); // ~100 Hz telemetry
}