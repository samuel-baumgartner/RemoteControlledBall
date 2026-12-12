# Ball v2 hardware — wiring, measurements, firmware

Everything about the v2 electronics in one place. CAD model: `CAD/Ball_ringgear_v2.FCStd`.
Firmware constants live in `firmware/config.h`; when this file and `config.h` disagree, fix one of them.

## Parts

| Part | Role |
|---|---|
| Espressif ESP32-S3-DevKitC-1 (62.74 × 25.40 mm) | controller. Replaces the NodeMCU |
| Two stepper-driver boards, 66 × 24 mm each, in the existing 69 × 54 mm tray | drive the 4 steppers. The single CNC-shield solid is this pair |
| Stepper on shield **X** | main drive: pinion on the shell's internal ring gear |
| Stepper on shield **Y** | weight-shift carriage (left/right steering) |
| Stepper on shield **Z** | side motor, drives an arm outside the shell |
| Stepper on shield **A** | side motor, drives the other arm |
| MPU6050 (GY-521) | pitch/roll of the pendulum |
| 2 push buttons | weight-shift end stops, both on A0 |

## Pin mapping

The pin table below is still the old NodeMCU map. It is not the ESP32-S3 wiring. "Shield pin" is the Arduino Uno pin number printed on the shield.

| NodeMCU | GPIO | Function | Shield pin |
|---|---|---|---|
| D0 | 16 | X STEP (main) | 2 |
| D3 | 0 | X DIR (main) | 5 |
| D1 | 5 | Y STEP (weight shift) | 3 |
| D4 | 2 | Y DIR (weight shift) | 6 |
| D5 | 14 | Z STEP (side arm) | 4 |
| D8 | 15 | Z DIR (side arm) | 7 |
| D6 | 12 | A STEP (side arm) | 12 (needs A jumper) |
| RX | 3 | A DIR (side arm) | 13 (needs A jumper) |
| D7 | 13 | MPU6050 SDA | — |
| D2 | 4 | MPU6050 SCL | — |
| A0 | — | both end-stop buttons (resistor ladder) | — |
| TX | 1 | serial log output (115200 baud) | — |
| 3V3 | — | MPU6050 VCC, button ladder, shield 5V logic pin (see below) | 5V |
| GND | — | common ground (ESP, shield, motor supply, MPU) | GND |

Serial only uses TX, because RX is A's DIR line. There are no free GPIOs left.

### Shield jumpers

- **EN → GND**: a jumper between the shield's EN pin (Uno pin 8) and GND keeps all drivers enabled permanently.
- **A axis**: the two jumpers that route Uno pins 12/13 to the A driver's STEP/DIR must be fitted, otherwise A does nothing.
- **Microstep jumpers**: none fitted, so every driver runs **full step (200 steps/rev)**. If you add them, change `MICROSTEPS` in `config.h`; all step counts in the firmware scale with it.

  | MS jumpers | A4988 | DRV8825 |
  |---|---|---|
  | none | full | full |
  | MS1 | 1/2 | 1/2 |
  | MS2 | 1/4 | 1/4 |
  | MS1 + MS2 | 1/8 | 1/8 |
  | all three | 1/16 | 1/32 |
- **Logic supply**: A4988 needs HIGH ≥ 0.7 × its logic voltage. Feed the shield's 5V pin from the ESP's **3V3** so the 3.3 V STEP/DIR signals are clean HIGHs. DRV8825 doesn't care.
- Set each driver's current limit (Vref) for its motor before running for long.

### Boot-strap pins (why the mapping looks odd)

The ESP8266 reads three pins at reset:

| Pin | Must be at boot | Used for |
|---|---|---|
| D3 / GPIO0 | HIGH (LOW = upload mode) | X DIR |
| D4 / GPIO2 | HIGH | Y DIR |
| D8 / GPIO15 | LOW | Z DIR |

DIR lines are high-impedance on the drivers, so they don't disturb booting. Nothing with a pull-up (such as I2C) may go on D8.

- Serial boot message `boot mode:(3,6)` means a normal boot. `boot mode:(1,6)` means GPIO0 was LOW, so the board sits in upload mode and the firmware never starts.
- **Known issue**: with the X DIR wire on D3, the board once booted into upload mode. Pulling the D3 wire made it boot. Either D3 was on the wrong shield pin, or the X driver pulls DIR low (damaged driver). Check: with power off, measure the resistance from the D3 wire to GND; it should be well above 10 kΩ. As a fallback, put X DIR on TX and give up serial logging.

## Weight-shift end stops (A0)

```
3V3 ──[button A, +x end]────────────┬──── A0
3V3 ──[button B, −x end]──[10 kΩ]───┤
                                    └──[10 kΩ]── GND
```

Measured A0 readings:

| State | A0 | Firmware threshold |
|---|---|---|
| nothing pressed | 6–21 | — |
| B pressed (−x) | 545–546 | ≥ 250 (`ENDSTOP_B_MIN`) |
| A pressed (+x) | 1024 | ≥ 800 (`ENDSTOP_A_MIN`) |

Sampling rate matters. Reading A0 every 5 ms all the time stops the access point from handing out DHCP addresses, so phones and laptops can't connect. The firmware therefore samples every **5 ms only while homing** and every **50 ms otherwise**.

## Verified directions and travel

Measured with the Y motor at 200 full steps/s, full step:

| Mechanism | DIR HIGH | DIR LOW |
|---|---|---|
| Weight shift (Y) | towards **+x**, presses **button A** | towards **−x**, presses **button B** |

- **Travel between buttons: 181 full steps.** That is 1 step to release the pressed button plus 180 steps until the other one triggers.
- Firmware coordinates: position 0 = where B triggers, +181 = where A triggers. In normal driving the carriage stays 4 steps away from both buttons (soft limits).

### Homing (on every boot, and via the "Home weight" button)

1. If B is already pressed, back off towards +x (fails after 40 steps: "button B stays pressed").
2. Drive towards −x at 200 steps/s until B triggers (fails after 400 steps: "button B never pressed"). Set position = 0.
3. Drive towards +x until A triggers (fails after 400 steps: "button A never pressed"). Store the travel; it must be 100–400 steps.
4. Set soft limits [4, travel − 4] and move to the centre. State becomes `ok`.

After homing, if a button triggers anyway (lost steps), the carriage stops moving into it and re-references its position to that end.

## Not verified yet

Fix these in `config.h` once checked on the real ball:

| Item | Setting | How to check |
|---|---|---|
| X and A motors work (they failed earlier, see D3 issue) | — | `motor_test` page, jog X and A |
| Main drive direction | `MAIN_FORWARD_DIR_HIGH` | joystick up should roll the ball forward |
| Steering direction | `STEER_RIGHT_IS_PLUS_X` | joystick right should turn right |
| Arm directions | `ARM_Z_POSITIVE_DIR_HIGH`, `ARM_A_POSITIVE_DIR_HIGH` | +degrees should turn both arms the same way |
| Which side Z and A arms are on | — | note it here |
| Speeds/accelerations (main, weight, arms) | `*_MAX_SPEED`, `*_ACCEL` | raise until the motors skip, then back off ~30 % |
| IMU zero offsets on the v2 pendulum (65° is from v1) | `PITCH_ZERO_OFFSET_DEG`, `ROLL_ZERO_OFFSET_DEG` | ball at rest should read pitch ≈ 0, roll ≈ 0 |
| Roll PID sign (PID is off by default) | `ROLL_PID_SIGN` | if the weight runs away from the target roll, flip it |

## Firmware

### Main firmware (`firmware/`)

- Build and flash: `pio run -t upload --upload-port /dev/ttyUSB0` from the repo root (FTDI adapter, 921600 baud).
- Opening the serial port resets the board (the adapter's RTS is wired to reset). Log: `pio device monitor`.
- Wi-Fi: open access point **`BallController`** (no password), page at **http://192.168.4.1**.
- Web UI source lives in `web/`. After editing it, run `python3 tools/embed_web_ui.py` to regenerate `firmware/index_html.h`, then flash.
- Step pulses come from a 20 kHz timer interrupt, so the maximum step rate is 10 kHz per motor. Motion uses trapezoidal acceleration.

Web UI controls:

- Joystick: Y axis = drive (main motor speed), X axis = steer (weight-shift position; with roll PID enabled, a target roll angle instead).
- STOP button, "Home weight" button.
- Arm sliders: Z and A in degrees (1:1 on the motor shaft), "Both to 0°", and "Set zero here" (makes the current arm positions 0°).
- Pitch-limit PID and roll PID panels. Values are saved in the browser.

HTTP API (all routes return the status JSON):

| Route | Parameters |
|---|---|
| `GET /api/status` | — |
| `/api/control` | `drive`, `steer` (−100..100) |
| `/api/arms` | `z`, `a` (degrees, absolute), `zero=1` |
| `/api/home` | — (re-run homing) |
| `/api/stop` | — (main ramps down, arms hold, homing cancelled) |
| `POST /api/pitch-limit` | `kp`, `ki`, `kd`, `th`, `fbMax` |
| `POST /api/roll-pid` | `en`, `kp`, `ki`, `kd`, `spMax`, `rTh`, `rlKp`, `rlKi`, `rlKd` |

Useful status fields: `homeState` (`homing` / `ok` / `failed` / `idle`), `travel`, `weightPos`, `endstop` (`none` / `A` / `B`), `inputs.a0`, `armZ` / `armA` (degrees), `pitchDeg`, `rollDeg`.

### Motor test firmware (`motor_test/`)

A standalone page for jogging single motors and checking wiring, independent of the main firmware.

- Flash: `cd motor_test && pio run -t upload --upload-port /dev/ttyUSB0`
- Wi-Fi **`BallMotorTest`**, page at http://192.168.4.1.
- One card per axis with selectable STEP/DIR pins, step count and speed. "Stop at button" halts a move when A0 changes, which is safe for the weight carriage. Shows A0 live.
- API: `/api/move?m=<0-3>&step=<GPIO>&dir=<GPIO>&steps=<n>&fwd=<1 = DIR HIGH>&half=<µs half period>&guard=<0|1>`, `/api/stop`, `/api/status`. Example (weight 50 steps towards button A at 200 steps/s): `/api/move?m=1&step=5&dir=2&steps=50&fwd=1&half=2500&guard=1`.

Flash the main firmware again afterwards.

### Laptop tools (`tools/`)

- `tools/ball_wifi.sh [SSID]`: keeps the laptop's Wi-Fi joined to the ESP (default `BallMotorTest`; pass `BallController` for the main firmware) while internet stays on LAN. It sets the NetworkManager profile to never-default and ignore-auto-dns, so only 192.168.4.x goes over Wi-Fi. Ctrl+C to stop.
- `tools/log_a0.py [interval_s] [host]`: prints A0 and the pressed button every 100 ms (motor_test firmware).
- `tools/embed_web_ui.py`: packs `web/` into `firmware/index_html.h`.

Note: the ESP8266 web server handles one client at a time. A stale browser tab that keeps polling can make the page feel dead for everyone else; close old tabs.

## Bench checklist (before mounting inside the ball)

1. **Boot**: power-cycle 10 times with everything wired. `BallController` must appear every time. If not, see the boot-strap pins section above.
2. **Homing**: after boot, the status shows `homeState: ok` and `travel` ≈ 181. Press each button by hand: the A0 readout shows ~1024 for A and ~545 for B.
3. **Weight shift**: full joystick left/right moves the carriage near each end without touching the buttons. Release, and it returns to the centre.
4. **Main drive**: push the joystick slowly from 0 to full forward/back. The motor ramps smoothly without skipping, and releasing stops it.
5. **Arms**: move each slider to ±90° and back to 0°. Both arms land where they started.
6. **STOP**: during motion, STOP ramps the main motor down and holds the arms.
7. **Thermal**: run all motors at moderate speed for 2–3 minutes. Drivers and regulator stay touchable, and the ESP doesn't reset under load changes.
8. **Cold reboots**: 5 cold reboots with the full wiring and motor power connected; homing succeeds every time.
