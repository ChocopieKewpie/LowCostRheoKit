# LCRK Wiring Instructions  
**Arduino Nano + HX711 + SSD1306 + A4988 + NEMA17**

These wiring instructions correspond exactly to the pin assignments used in the control code  
([/software/code.ino](/software/arduino/code.ino)).


---

## 1. Arduino Nano → A4988 Stepper Motor Driver

### A4988 → Arduino
| A4988 Pin | Arduino Pin | Function |
|-----------|-------------|----------|
| **STEP**  | **D9**      | Step pulse output (Timer1 ISR toggles this) |
| **DIR**   | **D8**      | Rotation direction |
| **EN**    | **D7**      | Enable (LOW = motor on) |
| **VDD**   | **5V**      | Logic power |
| **GND**   | **GND**     | Common ground |

### A4988 → Motor (NEMA17)
| Motor Wire | A4988 Pin |
|------------|-----------|
| **Coil A1** | **1A** |
| **Coil A2** | **1B** |
| **Coil B1** | **2A** |
| **Coil B2** | **2B** |


### A4988 → Motor Power
| A4988 Pin | Connects To |
|-----------|-------------|
| **VMOT**  | **12V +** (external power supply) |
| **GND** (VMOT side) | **12V –** |


---

## 2. Load Cell → HX711 Amplifier
| Load Cell Wire | HX711 Pin |
|----------------|-----------|
| **E+** | E+ |
| **E−** | E− |
| **A+** | A+ |
| **A−** | A− |

---

## 3. HX711 → Arduino Nano
| HX711 Pin | Arduino Pin |
|-----------|-------------|
| **DT (DOUT)** | **D3** |
| **SCK** | **D4** |
| **VCC** | **5V** |
| **GND** | **GND** |

---

## 4. SSD1306 OLED Display → Arduino Nano (I²C)
| OLED Pin | Arduino Pin |
|----------|-------------|
| **SDA** | **A4** |
| **SCL** | **A5** |
| **VCC** | **5V** |
| **GND** | **GND** |

---

## 5. Potentiometer (Speed Control) → Arduino Nano
| Pot Pin | Arduino Pin |
|---------|-------------|
| **Wiper (Middle)** | **A0** |
| **Side 1** | **5V** |
| **Side 2** | **GND** |

---

## Summary Table

| Component        | Connections |
|------------------|-------------|
| **A4988**        | STEP→D9, DIR→D8, EN→D7, VDD→5V, GND→GND, VMOT→12V+, VMOT-GND→12V–, Motor→(1A/1B/2A/2B) |
| **HX711**        | DT→D3, SCK→D4, VCC→5V, GND→GND, Load Cell A+/A−/E+/E− |
| **SSD1306 OLED** | SDA→A4, SCL→A5, VCC→5V, GND→GND |
| **Potentiometer**| Middle→A0, Side→5V, Side→GND |
| **Arduino Nano** | Supplies logic power, reads HX711, drives A4988 |

---

