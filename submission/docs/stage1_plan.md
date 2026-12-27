# Stage 1 Plan — CanSat Telemetry Board (OpenEDA Challenge, Space Electronics)

STATUS: APPROVED with changes (2026-12-22). No KiCad files were generated in Stage 1.
Workspace: `D:\eda_projects\cansat`

## Approval record

- Q1 board outline: **58 mm across-flats octagon** accepted (fits a 66 mm can; vertex
  radius 31.4 mm < 33 mm).
- Q2 cell/connector: **JST-PH 2-pin + solder pads** accepted (no 18650 holder).

### Stage 2 changes directed by the user

1. Add RXEN/TXEN control for the E22 (check module datasheet; use DIO2 for TXEN if
   supported) and allocate GPIOs.
2. Recompute LoRa airtime for the real payload (~100 B at SF7/BW125 is ~170 ms, not
   50 ms) and update the power budget. For the LDO, battery current = load current, so
   drop the 0.89 efficiency factor.
3. The MT3608 does not isolate its output when disabled. Add a load switch on the 5 V
   rail, or document that the rail sits near Vbat when off.
4. Verify the PB10/PB11 mapping (user believes USART3) against the datasheet.
5. Add pull-ups on all SPI CS lines, a bulk capacitor near the LoRa module, and keep the
   BME280 thermally away from the LDO and LoRa.
6. Check the MPU6050 lifecycle status and propose an alternative IMU if it is not
   recommended for new designs.
7. Save this Stage 1 plan to `docs/stage1_plan.md` (this file).

Legend: [V] = verified from a datasheet/vendor page. [U] = UNVERIFIED (estimate or to be
confirmed from a datasheet in Stage 2).

---

## 1) Block diagram

```
  USB-C J1 --[ESD opt]--> MCP73831 charger U8 --(STAT--> CHG LED)
                                   |
                                   v  (charge path to P+ node)
  Cell 3.7 V / 2000 mAh --> DW01A U9 + FS8205A Q1/Q2 protection --> SW1 power switch
        --> Q3 PMOS reverse-polarity block --> VBAT_SYS
        |
        +--> R divider 1M/680k --> PA0/ADC  (battery-voltage monitor)
        |
        +--> AP2112-3.3 LDO U6 --> +3.3 V rail:
        |        MCU U1 | BME280 U3 | MPU6050 U4 | E22 LoRa U2 | W25Q128 U5 | microSD J2
        |
        +--> MT3608 boost U7 (EN = MCU GPIO) --> +5 V rail:
                 expansion header 5V | optional USB-UART (DNP) | optional VBUS OR-ing (DNP)

  MCU interconnects:
    SPI1 (dedicated) --> LoRa E22          SPI2 (dedicated) --> microSD
    SPI3 (dedicated) --> W25Q128 flash     (three independent buses => storage redundancy)
    I2C1 (shared)     --> BME280 @0x76 + MPU6050 @0x68
    USART1            --> debug header / ROM bootloader      SWD 10-pin --> J4
    GPIO: LoRa DIO1/NRST/BUSY, SD card-detect, LED_ACT, LED_FLT, BUZZER, 5V_EN, VBAT_ADC
```

## 2) Component choices

| Ref | Part | Function | Key specs | Package | Reason |
|-----|------|----------|-----------|---------|--------|
| U1 | STM32L476RGT6 | MCU | 80 MHz CM4F, 1 MB flash / 128 KB SRAM, 3xSPI+QSPI, 3xI2C, 3xUSART+2xUART+LPUART, 3x12-bit ADC 5 Msps, RTC w/ calendar (VBAT 300 nA), USB OTG FS [V]; run 84 uA/MHz (L4 family [V]; exact L476 figure [U]) | LQFP64 10x10 [V] | Hand-solderable, pin headroom, RTC, Cube/HAL + RadioLib + FatFS ecosystem |
| U2 | Ebyte E22-900M22S (SX1262) | LoRa TX/RX | 850-930 MHz [V] (covers India 865-867), SPI <=10 MHz [V], on-board 32 MHz crystal [V], TX @22 dBm 119 mA typ / 124 mA max [V], RX 5.0/5.9 mA [V], sleep 2 uA [V], VCC 1.8-3.7 V ABS MAX - never 5 V [V], logic 1.8-3.7 V [V] | 14x20 mm stamp-hole [V] | Indian band, low TX peak, hand-solderable. Claims CE/FCC/RoHS only - no Indian compliance claimed |
| U3 | Bosch BME280 | temp + pressure (+humidity) | VDD 1.71-3.6 [V], I2C 400 kHz / SPI [V], addr 0x76/0x77 [V], sleep 0.1 uA, forced 1 Hz H+P+T 3.6 uA, measurement burst <=0.72 mA [V] | LGA-8 2.5x2.5x0.93 [V] | Required sensor, uA-level current, one part for T+P. Lifecycle/sourcing [U] (alt: BMP390) |
| U4 | TDK/InvenSense MPU6050 | 6-axis IMU | VDD 2.375-3.46 [V], I2C 400 kHz, addr 0x68/0x69 [V], gyro+accel 3.8 mA, accel-only LP 10-140 uA, full-chip idle 5 uA [V], DMP [V] | QFN-24 4x4 EP [V] | 6-axis requirement, low-power modes, mature libs. Lifecycle [U] - see Stage 2 change 6 |
| U5 | Winbond W25Q128JV (SOIC-8, 3.3 V) | redundant SPI flash | 16 MB, 2.7-3.6 V [U], dedicated SPI3 bus + own CS | SOIC-8 208 mil [V] | Hand-solderable; independent bus/CS => loss of SD does not affect flash. Currents [U] |
| U6 | Diodes AP2112-3.3 | 3.3 V LDO | 600 mA min, dropout 250 mV typ @600 mA (400 max @85 C), Iq 55 uA typ, EN pin, auto-discharge [V] | SOT-23-5 [V] | 1.9x headroom over 313 mA peak, low Iq |
| U7 | MT3608 | 5 V boost | Vin 2-24 V, 1.2 MHz, 4 A switch limit, 80 mOhm switch, FB 0.6 V, PFM Iq 100-200 uA [V] | SOT23-6 [V] | Cheap, hand-solderable, EN-gated. DNP option. Does NOT isolate output when off - see Stage 2 change 3 |
| U8 | Microchip MCP73831T-2OCI/OT (order code [U]) | Li-ion charger | VDD 3.75-6 V (USB), 15-500 mA programmable (2k -> ~500 mA [V]), thermal regulation [V], STAT [V] | SOT-23-5 [V] | Standard USB charge path; expect thermal foldback in SOT-23-5 |
| U9 | PJSEMICON DW01A | battery protection controller | OCP trip 4.30 V +/-50 mV (rel 4.10), OCD trip 2.40 V +/-100 mV (rel 3.00), OCP 150 mV typ, short-circuit 1.0 V fast, Iq 3 uA [V] | SOT-23-6 [V] | Over-charge / over-discharge / over-current / short-circuit |
| Q1Q2 | FS8205A | protection dual N-FET | ~25 mOhm each [V] | package conflicts across sources: SOP-8 vs SOT-23-6 [U] | Required by DW01A; verify in Stage 2 |
| Q3 | AO3401A P-FET | reverse-polarity block | -30 V, ~50 mOhm [U] | SOT-23 | mOhm drop vs diode. S = system side, D = battery P+, G = P- via 100k |
| Q4 | S8050 NPN + passive piezo | buzzer / recovery beacon | - | SOT-23 | Cheap audible beacon on landing |
| D1 | SS34 Schottky | boost diode | 3 A / 40 V [U] | SMA | Required by MT3608 (asynchronous boost) |
| L1 | 2.2-4.7 uH, Isat >=2 A, shielded | boost inductor | - | SMD | Stage 2 selection from vendor data |
| J1 | USB-C 16P receptacle | charge + optional debug USB | CC1/CC2 = 5.1k Rd each | Stage 2 selection | Charging input |
| J2 | microSD push-push + card-detect | SD storage | 3.3 V, SPI mode | Stage 2 selection | Redundant storage + card-detect |
| J3 | U.FL-R-SMT (Hirose or equiv) | antenna pigtail | 50 Ohm | Stage 2 selection | Antenna must exit the metal can |
| J4 | SWD 10-pin 2.54 mm | programming/debug | ARM Cortex 10-pin | TH | ST-Link / CubeProgrammer |
| J5 | UART 4-pin header | debug + ROM bootloader | USART1 | TH | Fallback programming |
| SW1 | slide switch | battery ON/OFF | >=1 A | Stage 2 selection | Power switch |
| J6 | JST-PH 2-pin + solder pads | battery input | - | - | Leaded cell (approved) |
| Y1 | 32.768 kHz crystal (LSE) | RTC timebase | 3215 or HC-49S | Stage 2 selection | RTC accuracy; LSI fallback acceptable |
| LED1-4 | 0603 LEDs | PWR / CHG / ACT / FLT | - | 0603 | Status (PWR from VBAT via 470R; CHG from STAT; ACT/FLT from MCU) |
| Pass | 0603 R/C | - | divider 1M/680k, RPROG 2k, I2C pull-ups 4.7k x2, gate R 100k, BOOT0 100k, LED R 470, SPI CS pull-ups, LoRa bulk cap | 0603 | >=0603 per constraint |
| U10 (DNP) | CH340N USB-UART | optional debug USB | package [U] | Stage 2 selection | Populate only if USB debug wanted |

**5 V rail justification:** nothing on the base board needs 5 V (every IC is <=3.6 V; E22
absolute max is 3.7 V). The boost powers (a) the 5 V pin on the expansion header, (b)
optional debug peripherals, (c) optional VBUS OR-ing for bench use. MT3608 is EN-gated and
DNP-able; U7/D1/L1 can be deleted with no other change. **Note (Stage 2 change 3):** the
MT3608 does not isolate its output when disabled, so the 5 V rail sits near Vbat when the
boost is off unless a load switch is added.

**Rejected MCU alternatives:** ESP32-S3 (power), RP2040 (QFN-56, poor sleep, no RTC),
STM32L432KCU6 (32-pin UFQFPN only), STM32WLE5JC (QFN48/WLCSP, thin docs), nRF52840
(QFN/aQFN only, BLE-centric).

## 3) MCU pin allocation (candidates — exact LQFP64 pin numbers/AFs finalized in Stage 2)

| Pin (cand.) | Function | Connected device/net | Notes |
|-------------|----------|----------------------|-------|
| PA5 | SPI1_SCK | LoRa SCK | SPI1 dedicated to LoRa |
| PA6 | SPI1_MISO | LoRa MISO | |
| PA7 | SPI1_MOSI | LoRa MOSI | |
| PA4 | GPIO | LoRa NSS (CS) | |
| PA3 | EXTI | LoRa DIO1 | wake/interrupt |
| PA2 | GPIO | LoRa NRST | |
| PB0 | GPIO in | LoRa BUSY | SX1262 command timing |
| PB12 | SPI2_NSS | microSD CS | |
| PB13 | SPI2_SCK | microSD CLK | |
| PB14 | SPI2_MISO | microSD MISO | |
| PB15 | SPI2_MOSI | microSD MOSI | |
| PB1 | GPIO in | microSD card-detect | |
| PC10 | SPI3_SCK | W25Q CLK | |
| PC11 | SPI3_MISO | W25Q DO | |
| PC12 | SPI3_MOSI | W25Q DI | |
| PC9 | GPIO | W25Q CS | alt: SPI3_NSS pin |
| PB6/PB7 | I2C1 SCL/SDA | BME280 + MPU6050 | AF4 candidate; 4.7k pull-ups to 3.3 V |
| PB2 | GPIO in | BME280 INT (optional) | DNP |
| PB3 | GPIO in | MPU6050 INT (optional) | DNP; PB3 = SWO alt (unused) |
| PA9 | USART1_TX | debug header / ROM bootloader | |
| PA10 | USART1_RX | debug header | |
| PB10/PB11 | USART3 TX/RX | spare / expansion | **Stage 2 change 4: verify AF (user says USART3, not USART2)** |
| PA0 | ADC1_IN? | VBAT divider (1M/680k) | exact ADC channel [U]; 100 nF at node |
| PC13 | GPIO out | LED_ACT (LoRa activity) | |
| PC14/PC15 | OSC32 | LSE 32.768 kHz | RTC |
| PD2 | GPIO out | LED_FLT (fault) | |
| PB4 | GPIO out | BUZZER (S8050 base, 1k) | candidate |
| PB8 | GPIO out | 5V_EN (MT3608) | candidate |
| PA13/PA14 | SWDIO/SWCLK | J4 | dedicated debug pins |
| NRST | reset | J4 + 100 nF | dedicated pin |
| BOOT0 | boot mode | 100k pulldown + test point | dedicated pin |
| - | - | LED_PWR (no pin) | from VBAT_SYS via 470R |

## 4) Bus map

- SPI1 (dedicated): LoRa E22. SCK/MISO/MOSI + CS_LORA. Run <=10 MHz.
- SPI2 (dedicated): microSD. CS_SD. SPI mode: init 400 kHz, then <=10 MHz.
- SPI3 (dedicated): W25Q128. CS_FLASH. <=10 MHz shared domain.
  => SD and flash on independent buses AND independent CS (full storage redundancy).
- I2C1 (shared, 400 kHz): BME280 @0x76 (SDO->GND), MPU6050 @0x68 (AD0->GND). No conflict [V].
- USART1: debug + ROM bootloader -> J5 (+ optional CH340 DNP).
- USART3 (PB10/PB11): spare/expansion [AF to be verified].
- SWD: 10-pin J4.
- ADC: VBAT divider on PA0 (1M/680k => 4.2 V -> 1.70 V; drain 2.5 uA; after SW1).

## 5) Power budget (Stage 1 values — superseded by Stage 2 change 2)

Stage 1 (10 s cycle, LoRa TX 50 ms, LDO eff 0.89): sleep ~0.19 mA; active 23.5 mAs/cycle;
avg 2.55 mA rail -> 2.86 mA battery -> ~595 h. Peak 3.3 V ~313 mA vs AP2112 600 mA (1.9x).
**These are recomputed in Stage 2 (change 2): LoRa TX ~170 ms, and battery current = load
current for the LDO (no 0.89 factor).**

## 6) Risks and assumptions

R1 Board outline: 58 mm octagon accepted (Stage 2). R2 Antenna must be external (Faraday).
R3 India 865-867 MHz regs NOT verified/claimed. R4 E22 SKU/RXEN-TXEN/sourcing [U].
R5 BME280 lifecycle [U]. R6 LDO dropout needs Vin >= ~3.55 V at peak; PVD stop ~3.4 V.
R7 SD write peak / W25Q currents [U]. R8 STM32L476 currents + pin/AF mappings [U].
R9 MCP73831 thermal foldback expected. R10 FS8205A package [U]. R11 Charger USB-only.
R12 Cell = JST-PH + pads (approved). R13 Single ground domain. R14 Runtime assumes duty cycle.

## 7) Parts needing verified symbol + footprint

All physical parts. Priority: STM32L476RGT6 (LQFP64), E22-900M22S (22-pin stamp module),
BME280 (LGA-8), MPU6050 (QFN-24-EP), W25Q128JV (SOIC-8), AP2112/MT3608/MCP73831/DW01A/
FS8205A/AO3401/S8050/SS34, LSE crystal, inductor; connectors (USB-C 16P, microSD, U.FL,
SWD 10-pin, UART, JST-PH, slide switch); 0603 passives from stock libraries. Process:
kicad-library-finder first, generate missing with kicad-library-generator, verify pin maps
against datasheets, record mapping JSON.