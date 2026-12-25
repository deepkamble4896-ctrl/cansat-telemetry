# CanSat Telemetry Board — Design Document

Status: schematic-stage document. No PCB layout exists yet.
Project: `D:\eda_projects\cansat`
Schematic sources: `generated/power/schematic/`, `generated/mcu/schematic/`, `generated/lora/schematic/`,
`generated/storage/schematic/`, `generated/sensors/schematic/`; assembled into the full hierarchy at
`full/cansat.kicad_sch`.
Evidence used for this document: exported full netlist (`kicad-cli sch export netlist --format kicadsexpr`
on `full/cansat.kicad_sch`), `erc_full.rpt`, `docs/netlist_review.md` (re-exported from that netlist),
`docs/stage1_plan.md`, `docs/stage2_decisions.md`, and the generator sources. Electrical rules were
checked by ERC only; no simulation, no hardware and no layout work was done.

Legend: [netlist] = confirmed in the exported netlist; [ERC] = ERC report; [calc] = arithmetic computed
from the stated inputs; [plan] = figure recorded in the project plan/decision notes (the plan's own
verified/unverified tags are kept); [assumption] = engineering assumption, not verified.

---

## 1. Requirements and how each is met

Requirements are taken from the approved Stage 1 plan, the Stage 2 directed changes, and the later
schematic changes (high-side battery switch, I2C header, test points, VBUS TVS, label-style drawing).

| # | Requirement | How it is met in the current schematic | Status / evidence |
|---|-------------|-----------------------------------------|-------------------|
| R1 | Fit a 58 mm across-flats octagonal board in a 66 mm can (mechanical) | Board outline was accepted in Stage 1 | Not verifiable in schematic; no PCB layout exists |
| R2 | Single Li-ion cell, JST-PH 2-pin battery connector with solder pads | J6 `Connector_Generic:Conn_01x02`, value `JST-PH 2P`, footprint `Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal`; J6.1 = CELL_P, J6.2 = BATT_N | [netlist] |
| R3 | USB-C 5 V charging (charge-only is acceptable) | USB-C 16P receptacle J1: VBUS = A4/A9/B4/B9, GND = A1/A12/B1/B12/SH; CC1 (A5) and CC2 (B5) each to GND through 5.1k (R1, R2). MCP73831 U8: VDD = VBUS, VBAT (pin 3) = BATT_P, PROG (pin 5) via R3 2k to GND, STAT (pin 1) sinks LED2 through R4 470 from VBUS. D+/D− (A6/A7/B6/B7) and SBU (A8/B8) left unconnected | [netlist]; R3 = 2k ~ 500 mA charge per plan [plan] |
| R4 | Cell protection and reverse-polarity protection | DW01A U9 + FS8205A Q1 dual N-FET: OD→G1_DRV→Q1.4, OC→G2_DRV→Q1.5, VCC via R6 470 (C3 100 nF), CS via R7 1k from GND (S2 side); Q1 D12 (1,8) = BAT_MID, S1 (2,3) = BATT_N, S2 (6,7) = GND. Q3 AO3401A between BATT_P (S) and CELL_P (D), G via R10 100k to BATT_N | [netlist] |
| R5 | Battery ON/OFF switching without battery current through the mechanical switch | Q7 AO3401A high-side P-FET: S = BATT_P (pin 2), D = VBAT_SYS (pin 3), G = Q7_G (pin 1); R18 100k gate-to-source (Q7_G–BATT_P). SW1 (JS202011CQN DPDT slide): pin 2 = Q7_G, pin 1 = GND, pins 3/4/5/6 no-connect. Only gate current (µA through 100k) flows through SW1 | [netlist] |
| R6 | 3.3 V rail for all electronics | U6 AP2112K-3.3: VIN (1) and EN (3) on VBAT_SYS, GND (2), VOUT (5) = +3V3, pin 4 NC. Input C4 10 µF + C5 100 nF, output C8 10 µF + C9 100 nF. LDO: battery current = load current (no efficiency factor) | [netlist]; rated 600 mA [plan] |
| R7 | 5 V rail, MCU-gated, with output isolation when disabled | U7 MT3608 boost: IN (5) = VBAT_SYS, EN (4) = 5V_EN, SW (1) = SW_X, GND (2), FB (3) = FB_NODE, pin 6 NC; L1 4.7 µH VBAT_SYS–SW_X; D1 SS34 K = B5_OUT (pin 1), A = SW_X (pin 2); R16 73.2k / R17 10k feedback (0.6 V → 4.99 V [calc]); C10 22 µF + C11 100 nF on B5_OUT, C6 10 µF + C7 100 nF on VBAT_SYS. Load switch Q5 AO3401A: S = B5_OUT (2), D = +5V (3), G = LS_GATE (1) pulled to S by R13 100k; Q6 2N7002 level shifter (G = LS_G via R12 1k from 5V_EN, S = GND, D = LS_GATE); R11 10k pulldown on 5V_EN; C12 10 µF on +5V | [netlist] |
| R8 | MCU with SWD, UART debug/bootloader, RTC crystal | U1 STM32L476RGT6 (LQFP-64): SWD on J4 (SWDIO PA13/J4.2, SWCLK PA14/J4.4, NRST/J4.10, +3V3 J4.1, GND 3/5/9; J4.6/7/8 NC); debug UART J5 (1 +3V3, 2 DBG_TX = PA9, 3 DBG_RX = PA10, 4 GND); BOOT0 (pin 60) with R20 100k pulldown and TP1; Y1 32.768 kHz on PC14/PC15 with C29/C30 10 pF; NRST C28 100 nF; decoupling C20–C24 100 nF, C25 4.7 µF; VDDA via FB1 600 Ω@100 MHz with C26 1 µF, C27 10 nF | [netlist] |
| R9 | LoRa telemetry on SPI1, with RXEN/TXEN control | U301 E22-900M22S: 9 VCC = +3V3; 6 RXEN = LORA_RXEN (MCU PA1); 7 TXEN and 8 DIO2 tied together on LORA_TXEN (DIO2 drives TXEN, firmware setting); 15 NRST = LORA_NRST (PA2); 13 DIO1 = LORA_DIO1 (PA3); 14 BUSY = LORA_BUSY (PB0); 19 NSS = CS_LORA (PA4, R21 10k pull-up); 18 SCK = LORA_SCK (PA5); 16 MISO = LORA_MISO (PA6); 17 MOSI = LORA_MOSI (PA7); 21 ANT = LORA_ANT_MOD; 1-5/10-12/20/22 GND. Local bulk caps C301 100 nF, C302 10 µF, C303 100 µF 10 V. Antenna: R302 0R from LORA_ANT_MOD to LORA_ANT, U.FL J301, C304/C305 DNP shunt caps | [netlist] |
| R10 | Temperature/pressure sensor and 6-axis IMU on I2C1 | U501 BME280 (LGA-8): CSB (2) = +3V3 (I2C mode), SDI (3) = I2C1_SDA, SCK (4) = I2C1_SCL, SDO (5) = GND (address 0x76), VDDIO (6) and VDD (8) = +3V3, GND 1/7. U502 ICM-42670-P (replacement for obsolete MPU6050): AP_SDO/AD0 (1) = GND (0x68), AP_CS (12) = +3V3 (I2C mode), AP_SCL (13) = I2C1_SCL, AP_SDA (14) = I2C1_SDA, INT1 (4) = IMU_INT (MCU PB3), FSYNC (7) = GND, VDDIO (5) and VDD (8) = +3V3, GND (6); INT2 (9) and RESV (2/3/10/11) unconnected. Pull-ups R501/R502 4.7k to +3V3. Decoupling C501–C505 (100 nF ×3, 2.2 µF, 10 nF) | [netlist] |
| R11 | Redundant storage: SPI flash on its own bus, microSD on its own bus | U401 W25Q128JVS (SOIC-8): CS (1) = CS_FLASH (PC9, R23 10k pull-up), DO (2) = FLASH_MISO (PC11), WP (3) = FLASH_WP (R401 10k pull-up), DI (5) = FLASH_MOSI (PC12), CLK (6) = FLASH_SCK (PC10), HOLD (7) = FLASH_HOLD (R402 10k pull-up), VCC (8) = +3V3; C401/C402 100 nF, C403 22 µF. J401 microSD: VDD (4) = +3V3, VSS (6) = GND, CMD (3) = SD_MOSI (PB15), CLK (5) = SD_SCK (PB13), DAT0 (7) = SD_MISO (PB14, R405 47k pull-up), DAT3/CD (2) = CS_SD (PB12, R22 10k pull-up), DAT1 (8) = SD_DAT1 (R403 47k pull-up), DAT2 (1) = SD_DAT2 (R404 47k pull-up), DET_A (10) = SD_DETECT (PB1, R406 47k pull-up to +3V3), DET_B (9) = GND, SH = GND | [netlist] |
| R12 | Battery voltage sense to ADC | R14 1M from VBAT_SYS to VBAT_ADC, R15 680k from VBAT_ADC to GND, C13 100 nF, VBAT_ADC → U1 pin 14 (PA0). 3.7 V → 1.498 V, 4.2 V → 1.70 V [calc]; divider drain 2.2 µA at 3.7 V [calc] | [netlist] |
| R13 | Expansion header for USART3 (PB10/PB11 verified as USART3, not USART2) | J7 1x05: 1 = +5V, 2 = +3V3, 3 = EXP_TX (PB10), 4 = EXP_RX (PB11), 5 = GND | [netlist]; PB10/PB11 = USART3 (AF7) per Stage 2 finding [plan] |
| R14 | 4-pin I2C header | J8 1x04: 1 = +3V3, 2 = GND, 3 = I2C1_SCL, 4 = I2C1_SDA | [netlist] |
| R15 | Test points | TP1 BOOT0, TP2 BATT_P, TP3 VBAT_SYS, TP4 +3V3, TP5 +5V, TP6 GND (power sheet); TP7 I2C1_SCL, TP8 I2C1_SDA, TP9 DBG_TX, TP10 DBG_RX (MCU sheet). All `TestPoint:TestPoint_Pad_D1.5mm` | [netlist] |
| R16 | VBUS transient protection | D2 SMAJ5.0A unidirectional TVS (5.0 V standoff, 400 W, SMA): pin 1 (cathode) = VBUS, pin 2 (anode) = GND; footprint `Diode_SMD:D_SMA` | [netlist]; part description from stock symbol `Diode:SMAJ5.0A` |
| R17 | Pull-ups on all SPI chip selects, bulk cap at LoRa, BME280 placed away from LDO/LoRa | R21/R22/R23 10k on CS_LORA/CS_SD/CS_FLASH; C301–C303 at U301 | Pull-ups & caps [netlist]; placement is a PCB-layout matter, not yet done |
| R18 | Schematic pass: ERC clean | ERC on `full/cansat.kicad_sch`: 0 errors, 3 warnings (all explained in §9) | [ERC] `erc_full.rpt` |
| R19 | Label-style drawing (short pin stubs + global net labels) | Power and MCU sheets: 129 and 125 global labels respectively on 2.54 mm stubs, 0 local labels; all sheets use global labels | [netlist]/file inspection |

---

## 2. Block diagram

```
                      +--------------------+
 USB-C J1             |  U8 MCP73831-2-OT  |  VBAT pin 3
 (16P, charge-only)-->|  VDD=VBUS          |----> BATT_P ----+--> C14 10uF, R6 470 --> DW01A VCC (C3 100nF)
   CC1 --R1 5.1k-->GND |  PROG=IPROG (R3 2k)|      |           |
   CC2 --R2 5.1k-->GND|  STAT --> LED2 <-- R4 470 <-- VBUS      |
   VBUS --D2 SMAJ5.0A--> GND (TVS)  |  |         |           |
   C1 10uF, C2 100nF on VBUS               |      |           |
                                           |      |           |
 Cell J6 (JST-PH 2P)                       |      |           |
   1 = CELL_P -----------------+---+       |      |           |
   2 = BATT_N ----------------+  |  |       |      |           |
                              |  |  |       |      |           |
              Q3 AO3401A (S=BATT_P, D=CELL_P, G=Q3_G via R10 100k to BATT_N)
                              |  |  |       |      |           |
   Battery protection:        |  |  |       |      |           |
     U9 DW01A (1=OD, 2=CS, 3=OC, 5=VCC, 6=GND=BATT_N, 4=TD NC)
     Q1 FS8205A (1,8=D12=BAT_MID; 2,3=S1=BATT_N; 4=G1; 5=G2; 6,7=S2=GND)
     R6 470 BATT_P->VCC_DW, C3 100nF VCC_DW-BATT_N, R7 1k GND->CS_DW
                              |
 BATT_P ---------------------+--> Q7 AO3401A high-side switch (S=BATT_P, D=VBAT_SYS, G=Q7_G)
   R18 100k Q7_G-BATT_P (gate pull-up)                SW1: 2=Q7_G, 1=GND, 3/4/5/6 NC
                              |
                         VBAT_SYS ----+--> R14 1M --> VBAT_ADC --+--> U1.14 (PA0), R15 680k, C13 100nF
                                      +--> R5 470 --> LED1 (PWR) --> GND
                                      +--> U6 AP2112K-3.3 (EN=VIN) --> +3V3 rail
                                      |       C4 10uF, C5 100nF in; C8 10uF, C9 100nF out
                                      +--> L1 4.7uH --> U7 MT3608 SW node --D1 SS34--> B5_OUT
                                      |       U7: IN=VBAT_SYS, EN=5V_EN (R11 10k pulldown),
                                      |       FB=FB_NODE (R16 73.2k to B5_OUT, R17 10k to GND)
                                      |       C6 10uF/C7 100nF in; C10 22uF/C11 100nF on B5_OUT
                                      |       B5_OUT -> Q5 AO3401A high-side load switch -> +5V
                                      |       Q5 G=LS_GATE (R13 100k to B5_OUT), driven by Q6 2N7002
                                      |       (G=LS_G via R12 1k from 5V_EN, S=GND); C12 10uF on +5V
                                      +--> U7.5 (boost input)

 +3V3 rail loads (all decoupled):
   U1 STM32L476RGT6 (VDD x4, VDDUSB, VBAT; VDDA via FB1 + C26/C27)
   U301 E22-900M22S (pin 9; C301 100nF, C302 10uF, C303 100uF 10V local)
   U501 BME280 (VDD, VDDIO)
   U502 ICM-42670-P (VDD, VDDIO)
   U401 W25Q128JVS (pin 8; C401/C402 100nF, C403 22uF)
   J401 microSD (pin 4)
   J4.1, J5.1, J7.2, J8.1 headers; R21/R22/R23/R401/R402/R501/R502/R28 pull-ups; TP4
 +5V rail loads: J7.1 (expansion), TP5, C12 (nothing else on the base board)

 MCU peripheral buses:
   SPI1: PA5/PA6/PA7 SCK/MISO/MOSI, PA4 CS_LORA  --> U301 E22-900M22S
   SPI2: PB13/PB14/PB15 SCK/MISO/MOSI, PB12 CS_SD --> J401 microSD (DAT0/CMD/DAT3)
   SPI3: PC10/PC11/PC12 SCK/MISO/MOSI, PC9 CS_FLASH --> U401 W25Q128JVS
   I2C1: PB6 SCL / PB7 SDA (R501/R502 4.7k) --> U501 BME280 0x76, U502 ICM-42670-P 0x68, J8, TP7/TP8
   USART1: PA9 TX / PA10 RX --> J5 (DBG_TX/DBG_RX, TP9/TP10)
   USART3: PB10 TX / PB11 RX --> J7.3/J7.4 (EXP_TX/EXP_RX)
   SWD: PA13 SWDIO, PA14 SWCLK, NRST --> J4
   LoRa control: PA1 RXEN, DIO2->TXEN (U301.7-U301.8), PA2 NRST, PA3 DIO1, PB0 BUSY
   LED_ACT PC8->R24->LED3, LED_FLT PD2->R25->LED4, BUZZER PB4->R26->Q4->BZ1 (+R27, R28)
   SD_DETECT PB1 (R406 47k pull-up); IMU_INT PB3; 5V_EN PB8

 LoRa antenna path: U301.21 (ANT) -- LORA_ANT_MOD --> R302 0R --> LORA_ANT --> J301 U.FL
                    C304 / C305 DNP shunt caps to GND
```

---

## 3. Part choices with reasons

Component values/footprints below are from the exported netlist [netlist]. Reasons/specs are from the
approved plan [plan]; items the plan marked [U] remain unverified.

### 3.1 Active devices

| Ref | Part | Footprint (as assigned) | Role | Reason / notes |
|-----|------|--------------------------|------|----------------|
| U1 | STM32L476RGT6 | `Package_QFP:LQFP-64_10x10mm_P0.5mm` | MCU | 80 MHz Cortex-M4F, 1 MB flash / 128 KB SRAM, 3×SPI + QSPI, 3×I²C, USART/UART, 12-bit ADC, RTC w/ calendar (VBAT ~300 nA), hand-solderable LQFP-64, pin headroom, Cube/HAL ecosystem [plan]. Chosen over ESP32-S3, RP2040, STM32L432KCU6, STM32WLE5JC, nRF52840 (reasons in plan) |
| U301 | E22-900M22S (Ebyte, SX1262) | `CanSat:E22-900M22S` (project-local footprint) | LoRa 850–930 MHz | Indian band 865–867 MHz, SPI ≤10 MHz, on-board 32 MHz crystal, 22 dBm TX, low sleep; never 5 V on VCC (abs max 3.7 V). CE/FCC/RoHS only claimed — no Indian compliance claim [plan]. Symbol/footprint are project-local because the stock library has none [docs/stage2_decisions.md]; pad size assumed (see Limitations) |
| U501 | BME280 | `Package_LGA:Bosch_LGA-8_2.5x2.5mm_P0.65mm_ClockwisePinNumbering` | Temperature + pressure (+humidity) | One part for T+P, I²C, 1.71–3.6 V, low current (3.6 µA forced 1 Hz) [plan]; lifecycle/sourcing [plan: U] |
| U502 | ICM-42670-P (TDK InvenSense) | `Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y` | 6-axis IMU | Replacement for MPU6050, which is obsolete (TDK PCN-000614). I²C address 0x68/0x69; LGA-14 with pins 2/3/10/11 reserved [docs/stage2_decisions.md]. Footprint choice recorded as user-inspected, not independently re-verified (`docs/stage2_decisions.md`) |
| U401 | W25Q128JVS | `Package_SO:SOIC-8_5.3x5.3mm_P1.27mm` | 16 MB SPI flash | Hand-solderable SOIC-8, own SPI3 bus and CS so SD-card loss does not affect flash [plan]; current draw [plan: U] |
| U6 | AP2112K-3.3 | `Package_TO_SOT_SMD:SOT-23-5` | 3.3 V LDO | 600 mA min, low dropout, 55 µA typ Iq, EN pin; ~4.7× headroom over the estimated 126.6 mA peak [plan] |
| U7 | MT3608 | `Package_TO_SOT_SMD:SOT-23-6` | 5 V boost | 1.2 MHz, 4 A switch limit, EN pin, SOT-23-6 hand-solderable [plan]; needs external isolation switch Q5 because it does not isolate when disabled (Stage 2 change 3) |
| U8 | MCP73831-2-OT | `Package_TO_SOT_SMD:SOT-23-5` | Li-ion charger | Standard USB charge controller; 2k PROG → ~500 mA [plan]; VDD 3.75–6 V range suits VBUS; expect thermal foldback in SOT-23-5 [plan] |
| U9 | DW01A | `Package_TO_SOT_SMD:SOT-23-6` | Protection controller | Overcharge 4.30 V ±50 mV, overdischarge 2.40 V ±100 mV, overcurrent 150 mV typ, short-circuit 1.0 V, 3 µA Iq [plan] |
| Q1 | FS8205A | `Package_SO:TSSOP-8_4.4x3mm_P0.65mm` | Dual N-FET for battery protection | Common-drain dual MOSFET (~25 mΩ each [plan: V]); TSSOP-8 package per Stage 2 finding |
| Q3, Q5, Q7 | AO3401A | `Package_TO_SOT_SMD:SOT-23` | P-MOSFETs: reverse-polarity block (Q3), 5 V load switch (Q5), battery high-side switch (Q7) | −30 V P-FET, low Rds [plan: U for 50 mΩ]; SOT-23 |
| Q6 | 2N7002 | `Package_TO_SOT_SMD:SOT-23` | N-FET level shifter for Q5 gate | Gates the 5 V load switch from 5V_EN (3.3 V logic); SOT-23 |
| Q4 | S8050 | `Package_TO_SOT_SMD:SOT-23` | NPN buzzer driver | Cheap buzzer / recovery beacon [plan]. Uses the stock `Transistor_BJT:MMBT3904` symbol because its SOT-23 pin order (1=B, 2=E, 3=C) matches; value is S8050 — see §9 warning 1 |
| D1 | SS34 | `Diode_SMD:D_SMA` | Boost rectifier | 3 A / 40 V Schottky [plan: U]; SMA |
| D2 | SMAJ5.0A | `Diode_SMD:D_SMA` | VBUS transient protection | Unidirectional TVS, 5.0 V standoff, 400 W, SMA(DO-214AC); stock symbol `Diode:SMAJ5.0A` |
| L1 | 4.7uH | `Inductor_SMD:L_2512_6332Metric_Pad1.52x3.35mm_HandSolder` | Boost inductor | 4.7 µH selection from the 2.2–4.7 µH range in the plan; saturation current is not verified here |
| Y1 | 32.768kHz | `Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm` | RTC crystal (LSE) | RTC timebase; load caps C29/C30 10 pF |

### 3.2 Connectors, switches, indicators, test points

| Ref | Value | Footprint | Role |
|-----|-------|-----------|------|
| J1 | USB-C 16P | `Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` | USB-C power input (charge-only; D+/D−/SBU unconnected) |
| J4 | SWD | `Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical` | SWD programming header (Cortex 10-pin order) |
| J5 | UART | `...:PinHeader_1x04_P2.54mm_Vertical` | Debug UART / ROM bootloader (with BOOT0 TP1) |
| J6 | JST-PH 2P | `Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal` | Battery connector |
| J7 | EXPANSION | `...:PinHeader_1x05_P2.54mm_Vertical` | +5 V, +3V3, EXP_TX/USART3 (PB10), EXP_RX (PB11), GND |
| J8 | I2C | `...:PinHeader_1x04_P2.54mm_Vertical` | I2C header: +3V3, GND, SCL, SDA |
| J301 | U.FL antenna | `Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical` | External antenna (antenna must exit the can) |
| J401 | microSD | `Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5` | microSD socket with card-detect |
| SW1 | JS202011CQN | `Button_Switch_THT:SW_CK_JS202011CQN_DPDT_Straight` | ON/OFF control — now only switches Q7's gate (pins 3–6 no-connect) |
| BZ1 | Passive piezo | `Buzzer_Beeper:Buzzer_12x9.5RM7.6` | Piezo buzzer |
| LED1 | LED (power) | `LED_SMD:LED_0603_1608Metric` | PWR indicator from VBAT_SYS via R5 470 |
| LED2 | LED (charge) | same | CHG indicator sunk by U8 STAT via R4 470 from VBUS |
| LED3, LED4 | LED_ACT, LED_FLT | same | Activity / fault indicators driven by PC8 / PD2 via R24/R25 1k |
| TP1–TP10 | BOOT0, BATT_P, VBAT_SYS, +3V3, +5V, GND, I2C1_SCL, I2C1_SDA, DBG_TX, DBG_RX | `TestPoint:TestPoint_Pad_D1.5mm` | Test points |

### 3.3 Passives (selected by function; all values from [netlist])

| Function | Parts |
|----------|-------|
| USB-C CC Rd | R1, R2 5.1k |
| VBUS input / charger | C1 10 µF, C2 100 nF, R3 2k (PROG), R4 470 + LED2 |
| Battery / protection | C14 10 µF (BATT_P), R6 470, C3 100 nF, R7 1k, R10 100k, R18 100k |
| Reverse-polarity / high-side switch | R10 100k (Q3 gate to BATT_N), R18 100k (Q7 gate to BATT_P) |
| Battery sense | R14 1M, R15 680k, C13 100 nF |
| 3.3 V LDO | C4 10 µF, C5 100 nF, C8 10 µF, C9 100 nF |
| 5 V boost | L1 4.7 µH, R16 73.2k, R17 10k, C6 10 µF, C7 100 nF, C10 22 µF, C11 100 nF, C12 10 µF |
| 5 V load switch | R13 100k, R12 1k, R11 10k, Q6, Q5 |
| Power LED | R5 470 + LED1 |
| MCU decoupling / reset / boot | C20–C24 100 nF, C25 4.7 µF, C28 100 nF, R20 100k, FB1, C26 1 µF, C27 10 nF, C29/C30 10 pF |
| LoRa decoupling / antenna | C301 100 nF, C302 10 µF, C303 100 µF 10 V, R302 0R, C304/C305 DNP |
| Flash / SD | C401, C402 100 nF, C403 22 µF, R401/R402 10k (WP/HOLD), R403–R406 47k (SD DAT1/DAT2/DAT0/DET), R22 10k (CS_SD), R23 10k (CS_FLASH) |
| Sensors | R501/R502 4.7k (I2C pull-ups), C501–C503 100 nF, C504 2.2 µF, C505 10 nF |
| LEDs / buzzer | R24/R25 1k, R26 1k, R27 10k, R28 1k, R21 10k (CS_LORA), Q4 |

---

## 4. Pin allocation

### 4.1 MCU U1 (STM32L476RGT6, LQFP-64) — from the exported netlist [netlist]

| Pin | Port / function | Net | Use |
|-----|-----------------|-----|-----|
| 1 | VBAT | +3V3 | Backup/RTC supply from main 3V3 rail |
| 2 | PC13 | (NC) | Unused, no-connect |
| 3 | PC14 | OSC32_IN | LSE crystal Y1.1 |
| 4 | PC15 | OSC32_OUT | LSE crystal Y1.2 |
| 5 | PH0 | (NC) | Unused, no-connect |
| 6 | PH1 | (NC) | Unused, no-connect |
| 7 | NRST | NRST | Reset; C28 100 nF, J4.10 |
| 8 | PC0 | (NC) | Unused, no-connect |
| 9 | PC1 | (NC) | Unused, no-connect |
| 10 | PC2 | (NC) | Unused, no-connect |
| 11 | PC3 | (NC) | Unused, no-connect |
| 12 | VSSA | GND | Ground |
| 13 | VDDA | VDDA | Analog supply via FB1 from +3V3; C26 1 µF, C27 10 nF |
| 14 | PA0 | VBAT_ADC | Battery divider sense (1M/680k) |
| 15 | PA1 | LORA_RXEN | LoRa RX enable GPIO |
| 16 | PA2 | LORA_NRST | LoRa reset |
| 17 | PA3 | LORA_DIO1 | LoRa DIO1 (interrupt/wake) |
| 18 | VSS | GND | Ground |
| 19 | VDD | +3V3 | Supply |
| 20 | PA4 | CS_LORA | SPI1 NSS / LoRa chip select (R21 10k pull-up) |
| 21 | PA5 | LORA_SCK | SPI1 SCK → U301.18 |
| 22 | PA6 | LORA_MISO | SPI1 MISO ← U301.16 |
| 23 | PA7 | LORA_MOSI | SPI1 MOSI → U301.17 |
| 24 | PC4 | (NC) | Unused, no-connect |
| 25 | PC5 | (NC) | Unused, no-connect |
| 26 | PB0 | LORA_BUSY | LoRa BUSY input |
| 27 | PB1 | SD_DETECT | microSD card detect (J401.10, R406 47k pull-up) |
| 28 | PB2 | (NC) | Unused, no-connect |
| 29 | PB10 | EXP_TX | USART3 TX → J7.3 |
| 30 | PB11 | EXP_RX | USART3 RX → J7.4 |
| 31 | VSS | GND | Ground |
| 32 | VDD | +3V3 | Supply |
| 33 | PB12 | CS_SD | SPI2 NSS / microSD chip select (R22 10k pull-up) |
| 34 | PB13 | SD_SCK | SPI2 SCK → J401.5 |
| 35 | PB14 | SD_MISO | SPI2 MISO ← J401.7 (R405 47k pull-up) |
| 36 | PB15 | SD_MOSI | SPI2 MOSI → J401.3 |
| 37 | PC6 | (NC) | Unused, no-connect |
| 38 | PC7 | (NC) | Unused, no-connect |
| 39 | PC8 | LED_ACT | Activity LED (R24 1k → LED3) |
| 40 | PC9 | CS_FLASH | SPI3 NSS / flash chip select (R23 10k pull-up) |
| 41 | PA8 | (NC) | Unused, no-connect |
| 42 | PA9 | DBG_TX | USART1 TX → J5.2, TP9 |
| 43 | PA10 | DBG_RX | USART1 RX ← J5.3, TP10 |
| 44 | PA11 | (NC) | Unused, no-connect |
| 45 | PA12 | (NC) | Unused, no-connect |
| 46 | PA13 | SWDIO | SWD data → J4.2 |
| 47 | VSS | GND | Ground |
| 48 | VDDUSB | +3V3 | Supply |
| 49 | PA14 | SWCLK | SWD clock → J4.4 |
| 50 | PA15 | (NC) | Unused, no-connect |
| 51 | PC10 | FLASH_SCK | SPI3 SCK → U401.6 |
| 52 | PC11 | FLASH_MISO | SPI3 MISO ← U401.2 |
| 53 | PC12 | FLASH_MOSI | SPI3 MOSI → U401.5 |
| 54 | PD2 | LED_FLT | Fault LED (R25 1k → LED4) |
| 55 | PB3 | IMU_INT | IMU INT1 interrupt (U502.4) |
| 56 | PB4 | BUZZER | Buzzer drive → R26 1k → Q4 base |
| 57 | PB5 | (NC) | Unused, no-connect |
| 58 | PB6 | I2C1_SCL | I²C1 clock (R501 4.7k pull-up) |
| 59 | PB7 | I2C1_SDA | I²C1 data (R502 4.7k pull-up) |
| 60 | BOOT0 | BOOT0 | R20 100k pulldown, TP1 |
| 61 | PB8 | 5V_EN | 5 V boost/load-switch enable |
| 62 | PB9 | (NC) | Unused, no-connect |
| 63 | VSS | GND | Ground |
| 64 | VDD | +3V3 | Supply |

### 4.2 E22-900M22S (U301) [netlist]

| Pin | Name | Net | Pin | Name | Net |
|-----|------|-----|-----|------|-----|
| 1–5 | GND | GND | 13 | DIO1 | LORA_DIO1 |
| 6 | RXEN | LORA_RXEN | 14 | BUSY | LORA_BUSY |
| 7 | TXEN | LORA_TXEN | 15 | NRST | LORA_NRST |
| 8 | DIO2 | LORA_TXEN | 16 | MISO | LORA_MISO |
| 9 | VCC | +3V3 | 17 | MOSI | LORA_MOSI |
| 10–12 | GND | GND | 18 | SCK | LORA_SCK |
| 20, 22 | GND | GND | 19 | NSS | CS_LORA |
| 21 | ANT | LORA_ANT_MOD | | | |

### 4.3 Sensors, flash, protection ICs [netlist]

| Ref | Pin map |
|-----|---------|
| U501 BME280 | 1 GND; 2 CSB = +3V3; 3 SDI = I2C1_SDA; 4 SCK = I2C1_SCL; 5 SDO = GND; 6 VDDIO = +3V3; 7 GND; 8 VDD = +3V3 |
| U502 ICM-42670-P | 1 AP_SDO/AD0 = GND; 2,3 RESV = NC; 4 INT1 = IMU_INT; 5 VDDIO = +3V3; 6 GND; 7 FSYNC = GND; 8 VDD = +3V3; 9 INT2 = NC; 10,11 RESV = NC; 12 AP_CS = +3V3; 13 AP_SCL = I2C1_SCL; 14 AP_SDA = I2C1_SDA |
| U401 W25Q128JVS | 1 ~CS = CS_FLASH; 2 DO = FLASH_MISO; 3 ~WP = FLASH_WP; 4 GND; 5 DI = FLASH_MOSI; 6 CLK = FLASH_SCK; 7 ~HOLD = FLASH_HOLD; 8 VCC = +3V3 |
| J401 microSD | 1 DAT2 = SD_DAT2; 2 DAT3/CD = CS_SD; 3 CMD = SD_MOSI; 4 VDD = +3V3; 5 CLK = SD_SCK; 6 VSS = GND; 7 DAT0 = SD_MISO; 8 DAT1 = SD_DAT1; 9 DET_B = GND; 10 DET_A = SD_DETECT; SH = GND |
| U8 MCP73831 | 1 STAT = CHG_STAT; 2 VSS = GND; 3 VBAT = BATT_P; 4 VDD = VBUS; 5 PROG = IPROG |
| U9 DW01A | 1 OD = G1_DRV; 2 CS = CS_DW; 3 OC = G2_DRV; 4 TD = NC; 5 VCC = VCC_DW; 6 GND = BATT_N |
| Q1 FS8205A | 1,8 D12 = BAT_MID; 2,3 S1 = BATT_N; 4 G1 = G1_DRV; 5 G2 = G2_DRV; 6,7 S2 = GND |
| Q3 / Q5 / Q7 AO3401A | 1 G, 2 S, 3 D: Q3 G=Q3_G, S=BATT_P, D=CELL_P; Q5 G=LS_GATE, S=B5_OUT, D=+5V; Q7 G=Q7_G, S=BATT_P, D=VBAT_SYS |
| Q6 2N7002 | 1 G = LS_G; 2 S = GND; 3 D = LS_GATE |
| U7 MT3608 | 1 SW = SW_X; 2 GND; 3 FB = FB_NODE; 4 EN = 5V_EN; 5 IN = VBAT_SYS; 6 NC |
| U6 AP2112K-3.3 | 1 VIN = VBAT_SYS; 2 GND; 3 EN = VBAT_SYS; 4 NC; 5 VOUT = +3V3 |
| J1 USB-C | A1/A12/B1/B12/SH = GND; A4/A9/B4/B9 = VBUS; A5 = CC1_RD (R1); B5 = CC2_RD (R2); A6/A7/B6/B7/A8/B8 = NC |
| J4 SWD | 1 +3V3; 2 SWDIO; 3 GND; 4 SWCLK; 5 GND; 9 GND; 10 NRST; 6,7,8 NC |
| J5 UART | 1 +3V3; 2 DBG_TX; 3 DBG_RX; 4 GND |
| J7 EXPANSION | 1 +5V; 2 +3V3; 3 EXP_TX; 4 EXP_RX; 5 GND |
| J8 I2C | 1 +3V3; 2 GND; 3 I2C1_SCL; 4 I2C1_SDA |
| SW1 | 1 = GND; 2 = Q7_G; 3,4,5,6 = NC |
| D2 SMAJ5.0A | 1 (cathode) = VBUS; 2 (anode) = GND |
| SW1/J6/J301 | J6.1 = CELL_P, J6.2 = BATT_N; J301.1 = LORA_ANT, J301.2 = GND |

---

## 5. Bus and I²C address map

| Bus | MCU pins | Devices / pins | Pull-ups / notes |
|-----|----------|----------------|------------------|
| SPI1 (LoRa) | PA5 SCK (21), PA6 MISO (22), PA7 MOSI (23), PA4 NSS (20) | U301: 18 SCK, 16 MISO, 17 MOSI, 19 NSS | R21 10k on CS_LORA; module limited to ≤10 MHz [plan] |
| SPI2 (microSD) | PB13 SCK (34), PB14 MISO (35), PB15 MOSI (36), PB12 NSS (33) | J401: 5 CLK, 7 DAT0 (MISO), 3 CMD (MOSI), 2 DAT3/CD (CS) | R22 10k on CS_SD; R405 47k on SD_MISO/DAT0; R403/R404 47k on DAT1/DAT2; R406 47k on SD_DETECT; card detect on PB1 (27) |
| SPI3 (flash) | PC10 SCK (51), PC11 MISO (52), PC12 MOSI (53), PC9 NSS (40) | U401: 6 CLK, 2 DO, 5 DI, 1 ~CS | R23 10k on CS_FLASH; R401/R402 10k pull-ups on ~WP / ~HOLD |
| I²C1 | PB6 SCL (58), PB7 SDA (59) | U501 BME280; U502 ICM-42670-P; J8 header; TP7/TP8 | R501, R502 4.7k to +3V3. IMU INT1 on PB3 (55) |
| USART1 | PA9 TX (42), PA10 RX (43) | J5.2 DBG_TX, J5.3 DBG_RX | TP9/TP10 test points; ROM bootloader via BOOT0 TP1 |
| USART3 | PB10 TX (29), PB11 RX (30) | J7.3 EXP_TX, J7.4 EXP_RX | Stage 2 finding: PB10/PB11 are USART3 (AF7), not USART2 |
| SWD | PA13 SWDIO (46), PA14 SWCLK (49), NRST (7) | J4.2, J4.4, J4.10 | J4 = 2×05 2.54 mm Cortex 10-pin order |
| ADC (analog) | PA0 (14) | R14 1M / R15 680k divider from VBAT_SYS, C13 100 nF | 1.50 V at 3.7 V, 1.70 V at 4.2 V [calc] |

I²C1 address map (7-bit):

| Device | Address | Address pin strapping | Other mode pins |
|--------|---------|-----------------------|-----------------|
| U501 BME280 | 0x76 | SDO (pin 5) tied to GND | CSB (pin 2) tied to +3V3 → I²C mode |
| U502 ICM-42670-P | 0x68 | AP_SDO/AD0 (pin 1) tied to GND | AP_CS (pin 12) tied to +3V3 → I²C mode; FSYNC (pin 7) tied to GND |
| J8 (external I²C port) | — | — | Shares the bus; devices attached must avoid 0x68 and 0x76 |

No address conflict on I²C1 (0x68 ≠ 0x76) [netlist].

---

## 6. Power budget and battery life

### 6.1 LoRa airtime (recomputed for ~100 B, SF7, BW125 kHz)

Semtech SX1262/SX127x time-on-air formula [calc]:

```
T_sym      = 2^SF / BW
T_preamble = (n_preamble + 4.25) * T_sym
n_payload  = 8 + max( ceil( (8*PL - 4*SF + 28 + 16*CRC - 20*IH) / (4*(SF - 2*DE)) ) * (CR + 4), 0 )
T_air      = T_preamble + n_payload * T_sym
```

Inputs: SF = 7, BW = 125000 Hz, CR = 1 (4/5), n_preamble = 8, PL = 100 bytes, CRC = 1 (on),
IH = 0 (explicit header), DE = 0 (low-data-rate optimize off at SF7/BW125).

```
T_sym      = 128 / 125000                 = 1.024 ms
T_preamble = (8 + 4.25) * 1.024 ms        = 12.544 ms
n_payload  = 8 + ceil(816 / 28) * 5       = 8 + 30*5 = 158 symbols
T_payload  = 158 * 1.024 ms               = 161.792 ms
T_air      = 12.544 + 161.792             = 174.336 ms
```

So one 100 B packet at SF7/BW125/CR4/5 takes **about 174 ms** (0.1743 s). This is consistent with the
"~170 ms" planning figure in `docs/stage1_plan.md` (that figure corresponds to roughly 97–99 B under the
same assumptions). No CAD (channel activity detection) or listen-before-talk overhead is included; the
transmit-only beacon model below does not schedule receive windows.

### 6.2 Budget model and assumptions

Every assumption is listed; only datasheet figures already recorded in the project plan are marked [plan],
everything else is an explicit engineering assumption.

| ID | Assumption | Value | Basis |
|----|------------|-------|-------|
| A1 | Reporting period, one 100 B telemetry packet per cycle, transmit-only (no RX window) | T = 10 s | Stage 1 §5 used a 10 s cycle; TX-only profile assumed |
| A2 | E22 TX current at 22 dBm | 119 mA typ | [plan: V] |
| A3 | E22 sleep current | 185 µA | Stage 2 budget basis (user-specified) |
| A4 | E22 RX current | 6.8 mA | Stage 2 budget basis (user-specified); used only in the RX sensitivity case |
| A5 | LoRa airtime per packet | 174.336 ms | [calc], §6.1 |
| A6 | MCU run current at 80 MHz | 84 µA/MHz × 80 MHz = 6.72 mA | L4 family figure [plan: V]; exact STM32L476 value [plan: U] |
| A7 | MCU active time per cycle (measurement + SPI/I²C + TX handling) | 0.30 s | [assumption] |
| A8 | MCU sleep (Stop + RTC) current | 2 µA | [assumption] |
| A9 | BME280 in forced 1 Hz T+P+H mode | 3.6 µA | [plan: V] |
| A10 | ICM-42670-P average current (low-power, periodic wake) | 0.2 mA | [assumption] — datasheet value not recorded/checked in this project |
| A11 | AP2112K-3.3 quiescent current | 55 µA typ | [plan: V] |
| A12 | DW01A quiescent current | 3 µA | [plan: V] |
| A13 | Battery sense divider drain (1M + 680k at 3.7 V) | 2.20 µA | [calc] |
| A14 | Power LED LED1 current (Vf = 2.0 V, R5 = 470 Ω, Vbat = 3.7 V) | 3.617 mA | [calc] with Vf [assumption] |
| A15 | LDO efficiency factor | none (battery current = load current) | Stage 2 change 2 |
| A16 | +5 V boost disabled and unloaded in the baseline | 0 mA | 5V_EN pulled low by R11; U7 shutdown current assumed negligible [assumption] |
| A17 | Cell capacity / nominal voltage | 2000 mAh / 3.7 V | Stage 1 block diagram |
| A18 | Storage writes (W25Q128, microSD) | 0 in baseline | [assumption]; logging rate is mission-dependent |
| A19 | Charge LED is off during discharge | — | LED2 is sourced from VBUS only |

### 6.3 Per-cycle budget at 3.7 V (10 s cycle) [calc]

| Item | Current (mA) | Time per cycle (s) | Charge (mAs) |
|------|-------------:|-------------------:|-------------:|
| E22 TX (22 dBm) | 119.000 | 0.174336 | 20.746 |
| E22 sleep | 0.185 | 9.825664 | 1.818 |
| MCU run 80 MHz | 6.720 | 0.300 | 2.016 |
| MCU Stop + RTC | 0.002 | 9.700 | 0.019 |
| BME280 forced 1 Hz | 0.0036 | 10.0 | 0.036 |
| ICM-42670-P (A10) | 0.200 | 10.0 | 2.000 |
| AP2112 LDO Iq | 0.055 | 10.0 | 0.550 |
| DW01A Iq | 0.003 | 10.0 | 0.030 |
| 1M/680k divider | 0.0022 | 10.0 | 0.022 |
| Power LED LED1 | 3.617 | 10.0 | 36.170 |
| **Total** | | | **63.407** |

Average battery current = 63.407 mAs / 10 s = **6.34 mA**.
Battery life = 2000 mAh / 6.341 mA = **315 h ≈ 13.1 days** (no aging/temperature derating applied).

Notes and sensitivity (all [calc]):
- The power LED alone is 36.17 mAs/cycle (57 % of the total). Without LED1/R5: 2.72 mA → **734 h ≈ 30.6 days**.
- Without the assumed ICM-42670-P term: 6.14 mA → 326 h (13.6 days).
- Without both LED and ICM: 2.52 mA → 792 h (33.0 days).
- If a 1 s receive window is added per 10 s cycle (E22 in RX, 6.8 mA instead of sleep): 7.00 mA → **286 h**.
- Peak 3.3 V rail estimate: E22 TX 119 mA + MCU run 6.72 mA + BME280 burst 0.72 mA + ICM 0.2 mA
  = **126.6 mA** → 4.7× headroom under the AP2112K-3.3 600 mA rating [plan]. LDO dropout headroom:
  plan notes Vin ≥ ~3.55 V needed at peak and PVD stop ~3.4 V [plan: U].
- Boost output: 0.6 V × (1 + 73.2k/10k) = 4.992 V [calc]; +5 V rail has no baseline load.
- Charge path (separate from discharge budget): R3 = 2k on PROG sets ~500 mA charge current [plan].

The budget is an estimate, not a measurement. The earlier Stage 1 figure (~595 h) used a 50 ms
transmit and an 0.89 LDO efficiency factor; its 23.5 mAs/cycle active charge is far too small to include
an always-on 3.6 mA power LED. It is superseded by this recomputation.

---

## 7. Protection features

| Feature | Parts / nets [netlist] | Behaviour |
|---------|------------------------|-----------|
| VBUS transient clamping | D2 SMAJ5.0A between VBUS and GND; C1 10 µF, C2 100 nF | Unidirectional TVS with 5.0 V standoff; clamps VBUS transients (e.g. hot-plug) to GND |
| USB-C sink signalling | R1, R2 5.1k on CC1/CC2 | Advertises a 5 V power sink; no data lines connected |
| Charger | U8 MCP73831, R3 2k PROG, LED2 + R4 470, C14 10 µF | Constant-current/constant-voltage Li-ion charge from VBUS; ~500 mA set by 2k; status LED |
| Overcharge / over-discharge / overcurrent / short circuit | U9 DW01A + Q1 FS8205A, R6 470, C3 100 nF, R7 1k | DW01A senses cell voltage via VCC_DW and current via CS_DW and drives the two back-to-back N-FET gates (G1_DRV, G2_DRV) |
| Reverse battery polarity | Q3 AO3401A, R10 100k | P-FET in the positive path (S = BATT_P, D = CELL_P); R10 references the gate to BATT_N |
| High-side battery switch (no battery current in SW1) | Q7 AO3401A, R18 100k, SW1 | R18 holds Q7 gate at source (off) with SW1 open; SW1 closed pulls Q7_G to GND, turning Q7 on. SW1 carries only gate current |
| 5 V rail isolation when boost disabled | Q5 AO3401A, R13 100k, Q6 2N7002, R12 1k, R11 10k | Default off: R11 holds 5V_EN low, Q6 off, R13 pulls Q5 gate to its source (B5_OUT). 5V_EN high turns Q6 on and pulls LS_GATE low → Q5 on |
| Boost enable default-off | R11 10k pulldown on 5V_EN | U7 EN is low unless the MCU drives PB8 high |
| SPI chip-select pull-ups | R21, R22, R23 10k on CS_LORA, CS_SD, CS_FLASH | Keep LoRa, microSD and flash deselected while MCU pins are high-impedance (reset/boot) |
| Flash WP/HOLD pull-ups | R401, R402 10k | Flash write-protect and HOLD inactive by default |
| microSD line pull-ups | R403–R406 47k on DAT1, DAT2, DAT0, DET_A | Defined levels on unused/undriven SD lines |
| I²C pull-ups | R501, R502 4.7k on SCL/SDA | Required for open-drain I²C1 |
| LoRa supply decoupling | C301 100 nF, C302 10 µF, C303 100 µF 10 V at U301 (+3V3) | Local reservoir for transmit current pulses |
| Battery voltage sense | R14 1M / R15 680k, C13 100 nF | Scales 4.2 V to 1.70 V; high-impedance divider limits drain to ~2.2 µA |
| MCU reset / boot | C28 100 nF on NRST; R20 100k BOOT0 pulldown | Reset filtering; BOOT0 low at reset (boot from flash) |
| Analog supply filtering | FB1 600 Ω@100 MHz, C26 1 µF, C27 10 nF (VDDA) | Isolates VDDA from digital +3V3 noise |

---

## 8. Schematic structure and verification performed

- Five hierarchical sheets: `power`, `mcu`, `lora`, `storage`, `sensors` under `full/cansat.kicad_sch`.
- Power and MCU sheets are drawn label-style: every connected pin has a 2.54 mm stub wire ending in a
  global net label (power: 129 stubs/labels, 10 no-connect markers; MCU: 125 stubs/labels, 21 no-connect
  markers; 0 local labels on both). No long wires.
- `VBAT_ADC` and `5V_EN` are global labels on both power and MCU sheets and connect across sheets [netlist].
- PWR_FLAG on VDDA (`#FLG22`, MCU sheet, VDDA supplied through FB1). Power sheet flags: `#FLG01` GND,
  `#FLG02` VBUS, `#FLG03` VCC_DW, `#FLG04` BATT_N, `#FLG05` VBAT_SYS, `#FLG06` +5V.
- Exported netlist: 116 components (excluding PWR_FLAG markers), 73 connected nets, 39 unconnected pins
  (explicit no-connect markers or NC-type pins).
- `docs/netlist_review.md` re-exported from this netlist (net → pins with pin functions).

---

## 9. ERC result and warning explanations

Report: `erc_full.rpt` (kicad-cli 10.0.9, `kicad-cli sch erc -o erc_full.rpt full/cansat.kicad_sch`).

```
** ERC messages: 3  Errors 0  Warnings 3
```

Per sheet: `/Power/`, `/Mcu/`, `/Lora/`, `/Storage/`: no messages. `/Sensors/`: two warnings. Root: one warning.

| # | Rule | Message (verbatim summary) | Explanation |
|---|------|----------------------------|-------------|
| 1 | lib_symbol_mismatch | Symbol 'MMBT3904' doesn't match copy in library 'Transistor_BJT' (Q4 @ 66.04, 176.53 mm) | Q4 is an S8050 NPN in SOT-23 and uses the stock MMBT3904 symbol because its pin order (1=B, 2=E, 3=C) matches the SOT-23 S8050. The embedded library copy differs from the installed Transistor_BJT library copy. Value/footprint are correct for S8050; the warning is about the symbol-library copy, not a connectivity error |
| 2 | pin_to_pin | Pins of type Bidirectional and Power output are connected: U501 pin 5 [SDO] and #FLG01 pin 1 [Power output] | BME280 SDO is tied to GND to set I²C address 0x76. GND also carries the power-sheet PWR_FLAG #FLG01 (power_out), required so ERC sees GND as a driven rail. Bidirectional pin meets power_out pin on the same net → warning |
| 3 | pin_to_pin | Pins of type Bidirectional and Power output are connected: U502 pin 1 [AP_SDO/AD0] and #FLG01 pin 1 [Power output] | Same as #2: ICM-42670-P AP_SDO/AD0 is tied to GND to set address 0x68, and GND carries PWR_FLAG #FLG01 |

Both pin_to_pin warnings are side effects of using PWR_FLAG on GND that also has address-strap pins
tied to it; no unintended connection exists (the netlist has U501.5 and U502.1 in GND only).

ERC report "Ignored checks" (rules disabled by defaults/config, so the 0-error result does not cover them):
- Global label only appears once in the schematic
- Four connection points are joined together
- SPICE model issue
- Assigned footprint doesn't match footprint filters

Standalone-sheet ERC (context): `erc_power.rpt` 0 violations; `erc_mcu.rpt` 0 errors, 18 warnings
(17 isolated_pin_label for nets that complete on other sheets + the MMBT3904 mismatch).

---

## 10. Limitations and unverified items

1. **E22 pad size assumed.** The `CanSat:E22-900M22S` footprint pad size of 1.0 × 1.8 mm is an
   assumption; it has not been confirmed against the module mechanical drawing. Pad positions come from
   the earlier datasheet reading (`lib/README.txt`, `docs/stage2_decisions.md`).
2. **No simulation.** Nothing was SPICE-simulated, thermally simulated, or timing-analyzed. ERC checks
   schematic rules only.
3. **No hardware test.** No board was built, no bench measurements exist; all currents, voltages and
   battery life are calculated estimates with explicitly stated assumptions (§6.2), not measured values.
4. **No PCB layout.** Placement, routing, DRC, copper, EMC, thermal placement (e.g. keeping the BME280
   away from LDO/LoRa) and the 58 mm octagonal outline are not done. Footprints are assigned in the
   schematic only and were not verified against physical parts, except as recorded in the project notes.
5. **ERC ignored rules.** The four default-disabled checks listed in §9 were not evaluated.
6. **ERC warnings remain.** Three warnings (§9) are open, not tool errors in connectivity.
7. **ICM-42670-P footprint/pinout evidence.** `Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y` with
   pin 1 top-left / counter-clockwise is recorded as user-inspected (`docs/stage2_decisions.md`); it was
   not independently re-verified here. Reserved pins 2/3/10/11 are left unconnected; the datasheet
   tie-off rule for these pins has not been confirmed.
8. **E22 TXEN-DIO2 strap.** Pins 7 (TXEN) and 8 (DIO2) of U301 are tied together on LORA_TXEN; this
   assumes firmware configures DIO2 as the TXEN output. Not simulated or tested.
9. **Power budget assumptions.** The 10 s reporting period, 0.30 s MCU active time, 2 µA MCU sleep,
   0.2 mA ICM-42670-P average, LED Vf = 2.0 V, zero storage-write energy and negligible boost shutdown
   current are assumptions; the 2000 mAh capacity is nominal with no ageing or temperature derating.
   Battery life (≈315 h ≈ 13 days with the power LED; ≈734 h without) is an estimate only.
10. **Datasheet figures.** Specs quoted from `docs/stage1_plan.md` keep the plan's original [V]/[U] tags;
    they were not re-checked against datasheets while writing this document. BME280 lifecycle/sourcing
    and MPU6050 replacement details are as recorded in the project notes.
11. **Regulatory / RF compliance.** Operation in the Indian 865–867 MHz band is not verified or claimed;
    the module's CE/FCC/RoHS claims do not establish Indian compliance [plan].
12. **Unused / optional items.** USB-C D+/D−/SBU pins are unconnected (charge-only, by design);
    C304/C305 are DNP tuning pads; the optional CH340N (U10, DNP in the plan) is not present in the
    schematic; no USB data or USB-PD.
13. **Documentation scope.** This document describes the current schematic and recomputes the budget
    from recorded figures; `docs/stage2_decisions.md` is a running decision log from earlier steps and
    may lag the current schematic.

---

## 11. Assumption register (quick list)

- 10 s reporting cycle, one 100 B packet per cycle, transmit-only (no RX window, no CAD).
- LoRa modulation: SF7, BW 125 kHz, CR 4/5, preamble 8, explicit header, CRC on, DE off.
- E22: TX 119 mA (22 dBm), sleep 185 µA, RX 6.8 mA.
- MCU: 6.72 mA active (84 µA/MHz × 80 MHz), 0.30 s active per cycle, 2 µA Stop.
- BME280 3.6 µA forced 1 Hz; ICM-42670-P 0.2 mA average; AP2112 Iq 55 µA; DW01A Iq 3 µA.
- LED1 Vf = 2.0 V → 3.617 mA through R5 470 Ω from 3.7 V.
- No storage-write energy in baseline; 5 V boost disabled/unloaded; charge LED off while discharging.
- LDO battery current = load current (no efficiency factor).
- Battery: 2000 mAh, 3.7 V nominal, no derating.
