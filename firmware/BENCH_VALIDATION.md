# Bench Validation Checklist

Use this checklist before mounting electronics inside the ball.

## 1) Boot Safety (D3/D4 as I2C)

1. Power off motors, keep only ESP8266 + MPU6050 connected.
2. Power-cycle the board 10 times.
3. Confirm the AP `BallController` appears every boot.
4. If boot fails intermittently:
   - Check that `SDA (D3/GPIO0)` and `SCL (D4/GPIO2)` are not pulled low at boot.
   - Set `USE_FALLBACK_I2C_PINS=true` in `config.h` and rewire to fallback pins.

## 2) Stepper Axis Test (Forward/Backward)

1. Connect stepper driver + motor only.
2. Open `http://192.168.4.1` in phone browser.
3. Move Forward/Backward slider slowly from 0 to +/-30, then to +/-100.
4. Confirm:
   - Positive command rotates in intended forward direction.
   - Negative command rotates in reverse direction.
   - Releasing slider returns command to zero and motor stops.

## 3) Forward/Back Axis Test (BTS7960, Left/Right on UI)

1. Connect only the BTS7960 module + forward/back motor. Tie **R_EN** and **L_EN** high; **RPWM → D6**, **LPWM → D5**; motor on **M+/M−**; battery on **B+/B−** (common GND with ESP).
2. Move Left/Right slider from 0 to +/-30, then +/-100.
3. Confirm:
   - Positive command drives one direction.
   - Negative command drives opposite direction.
   - Zero command removes drive.

## 4) Watchdog Timeout Test

1. Apply non-zero command on either axis.
2. Disable phone Wi-Fi or close browser tab.
3. If `COMMAND_TIMEOUT_MS` is not 0, confirm motors stop after that many ms without a control packet.

## 5) Thermal and Power Sanity

1. Run both motors at moderate command (30-50%) for 2-3 minutes.
2. Check motor drivers and regulator temperatures remain in safe range.
3. Verify no ESP8266 resets during motor load changes.

## 6) Integration Before In-Ball Install

1. Connect both motor systems together.
2. Repeat command and stop tests.
3. Repeat at least 5 cold reboots with full wiring connected.
