/*
 * DPKB - Pintu Keluar
 * Sketch Arduino untuk portal pintu keluar parkir.
 *
 * Kode ini identik dengan pintu_masuk.ino.
 * Perbedaan logika masuk/keluar dikelola sepenuhnya di sisi Python
 * (main_masuk.py dan main_keluar.py).
 *
 * Komponen:
 *   - RFID RC522 (SPI: pin 9-13, daya 3.3V)
 *   - Servo Motor (pin 6)
 *   - LED Hijau (pin 4 via 220 Ohm)
 *   - LED Merah (pin 3 via 220 Ohm)
 *   - Buzzer (pin 7)
 *
 * Protokol komunikasi serial (9600 baud):
 *   Arduino -> Python: SIAP, KARTU:<UID_HEX>, PORTAL_TUTUP
 *   Python -> Arduino: BUKA, TOLAK
 */

#include <SPI.h>
#include <MFRC522.h>
#include <Servo.h>

#define SS_PIN 10
#define RST_PIN 9
#define LED_HIJAU 4
#define LED_MERAH 3
#define BUZZER 7
#define SERVO_PIN 6

MFRC522 rfid(SS_PIN, RST_PIN);
Servo portal;

void setup() {
    Serial.begin(9600);
    SPI.begin();
    rfid.PCD_Init();

    portal.attach(SERVO_PIN);
    portal.write(0);

    pinMode(LED_HIJAU, OUTPUT);
    pinMode(LED_MERAH, OUTPUT);
    pinMode(BUZZER, OUTPUT);

    // Kondisi awal: portal tertutup, LED merah menyala
    digitalWrite(LED_HIJAU, LOW);
    digitalWrite(LED_MERAH, HIGH);

    Serial.println("SIAP");
}

void bukaPortal() {
    // Nyalakan LED hijau, matikan LED merah
    digitalWrite(LED_HIJAU, HIGH);
    digitalWrite(LED_MERAH, LOW);

    // Buka portal (servo ke 90 derajat)
    portal.write(90);

    // Tunggu 5 detik sebelum menutup otomatis
    delay(5000);

    // Tutup portal (servo kembali ke 0 derajat)
    portal.write(0);
    digitalWrite(LED_HIJAU, LOW);
    digitalWrite(LED_MERAH, HIGH);

    // Beritahu Python bahwa portal sudah tertutup
    Serial.println("PORTAL_TUTUP");
}

void tolakAkses() {
    // Buzzer berbunyi 3x pendek
    for (int i = 0; i < 3; i++) {
        digitalWrite(BUZZER, HIGH);
        delay(200);
        digitalWrite(BUZZER, LOW);
        delay(200);
    }
}

void loop() {
    // Cek apakah ada kartu RFID baru
    if (rfid.PICC_IsNewCardPresent() && rfid.PICC_ReadCardSerial()) {
        String uid = "";
        for (byte i = 0; i < rfid.uid.size; i++) {
            if (rfid.uid.uidByte[i] < 0x10) uid += "0";
            uid += String(rfid.uid.uidByte[i], HEX);
        }
        uid.toUpperCase();

        // Kirim UID ke Python
        Serial.println("KARTU:" + uid);

        rfid.PICC_HaltA();
        rfid.PCD_StopCrypto1();
    }

    // Cek perintah dari Python
    if (Serial.available()) {
        String perintah = Serial.readStringUntil('\n');
        perintah.trim();

        if (perintah == "BUKA") {
            bukaPortal();
        } else if (perintah == "TOLAK") {
            tolakAkses();
        }
        // Perintah lain diabaikan (keamanan RF-IOT-03)
    }
}
