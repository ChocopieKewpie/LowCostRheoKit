# LCRK Software Setup, Calibration, and Testing Guide

## 1. Upload the LCRK Control Code
1. Install the **Arduino IDE**.
2. Open the main control script located at:  
   **`/software/arduino/code.ino`**
3. Select **Arduino Nano** as the board.
4. Choose the correct COM port.
5. Upload the code to the device.

---

## 2. Calibrate the Load Cell
1. Ensure the load cell is completely **unloaded** and run the **tare** command to set the zero point.
2. Open and upload the calibration sketch located at:  
   **`/software/arduino/HX711_calibrate.ino`**
3. Place a **known mass** (e.g., 50 g, 100 g) onto the load cell or torque arm.
4. Read the raw values in the Serial Monitor.
5. Use the calibration sketch’s output to compute your **calibration factor**.
6. Enter the updated calibration factor inside `code.ino`.

---

## 3. Test the Stepper Motor and Speed Output
1. Use the potentiometer to slowly increase rotation speed.
2. Confirm the motor rotates smoothly without vibration or stalling.
3. Verify that the **RPM displayed on the OLED** matches expected values.
4. If your build includes an IR or optical sensor, confirm that it correctly detects rotation pulses.

---

## 4. Verify Data Logging
1. Open the Serial Monitor at **115200 baud**.
2. Confirm the system outputs:
   - Time (ms)  
   - RPM  
   - Force (g)  
3. Save or log this data for later analysis (CSV-compatible).

---

## 5. Final Assembly and Testing

### 5.1 Assemble the LCRK Hardware
1. Mount the stepper motor using **M3 screws**.
2. Insert bearings and ensure the vane shaft is aligned.
3. Tighten the **5 mm → 8 mm shaft coupler** between the motor shaft and vane shaft.

### 5.2 Alignment Check
- Rotate the vane gently by hand.  
- Confirm it spins freely with no friction or scraping.  
- Realign bearings if needed.

### 5.3 Prepare a Non-Newtonian Test Fluid
Suggested mixtures include:

- **Cornstarch–water slurry (Oobleck)** — shear-thickening  
- **Bentonite clay slurry** — yield-stress and shear-thinning  
- **Sand–water mixtures (20–60 vol%)** — debris-flow analogue  
- **Xanthan gum solution** — strong shear-thinning behaviour  

### 5.4 Run the LCRK
1. Fill the test cup with your chosen non-Newtonian fluid.
2. Start the system at low RPM and gradually increase speed.
3. Monitor the OLED for:
   - RPM  
   - Force (g)  
   - Steps per second (SPS)


---
