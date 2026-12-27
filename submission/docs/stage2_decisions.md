CONFIRMED FINDINGS (stage 2)
- E22-900M22S is SPI. Pins: 1-5 GND, 6 RXEN, 7 TXEN, 8 DIO2, 9 VCC, 10-12 GND, 13 DIO1, 14 BUSY, 15 NRST, 16 MISO, 17 MOSI, 18 SCK, 19 NSS, 20 GND, 21 ANT, 22 GND. TXEN may be driven by DIO2; RXEN needs an MCU GPIO. Sleep is about 185 uA, RX about 6.8 mA. VCC max 3.7 V.
- MPU6050 is obsolete (TDK PCN-000614). Replacement: ICM-42670-P, I2C address 0x68/0x69. LGA-14 pins: 1 AP_SDO/AD0, 4 INT1, 5 VDDIO, 6 GND, 7 FSYNC, 8 VDD, 9 INT2, 12 AP_CS, 13 AP_SCL, 14 AP_SDA, 2/3/10/11 reserved. For I2C: AD0 to GND, CS to VDDIO.
- PB10/PB11 are USART3 (AF7), not USART2.
- FS8205A is TSSOP-8, common drain: 1 and 8 D12, 2 and 3 S1, 4 G1, 5 G2, 6 and 7 S2.
- DW01A SOT-23-6: 1 OD, 2 CS, 3 OC, 4 TD, 5 VCC, 6 GND. Wiring: OD to G1, OC to G2, CS to S2 via 1-2 k, VCC via 470 ohm with 0.1 uF.
- MT3608 SOT23-6: 1 SW, 2 GND, 3 FB, 4 EN, 5 IN. FB is 0.6 V. A 73.2k/10k divider gives about 5 V. EN threshold is 1.5 V.
- Stock KiCad symbols exist for STM32L476RGTx, W25Q128JV, AP2112K-3.3, MCP73831, AO3401A, BME280, DW01A, MT3608, SS34, S8050.
- Stock symbols do NOT exist for E22-900M22S, ICM-42670-P and FS8205A. The user authorised project-local symbols and footprints, with the mechanical-drawing source and revision recorded, and pin-map tables saved in docs/.
- Budget to redo: LoRa airtime about 170 ms, no LDO efficiency factor, E22 sleep 185 uA, RX 6.8 mA.
STILL TO DO: three local symbols and footprints, 5 V rail load switch, RXEN/TXEN GPIOs, CS pull-ups, LoRa bulk capacitor, hierarchical schematic, ERC.

STATUS NOTE (library + schematic state)
- lib/CanSat.kicad_sym contains three project-local symbols: E22-900M22S, ICM-42670-P, FS8205A.
- lib/CanSat.pretty contains E22-900M22S.kicad_mod. Local footprint for ICM-42670-P and FS8205A not yet in this .pretty (mapped to stock KiCad libraries instead, see below).
- ICM-42670-P footprint: Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y. Pin 1 top-left, counter-clockwise. Source of evidence: user inspection - not independently re-verified by me.
- FS8205A footprint: Package_SO:TSSOP-8_4.4x3mm_P0.65mm.
- E22 pad size 1.0 x 1.8 mm is an ASSUMPTION - not yet confirmed against the module mechanical drawing.
- generated/power/schematic currently reports 9 ERC errors (content not yet reviewed/triaged).

STATUS NOTE (label-style power + MCU sheets, full project rebuilt)
- Power and MCU sheets are now drawn as short pin stubs (2.54 mm) ending in global net labels instead of long wires; parts, values, footprints and pin-to-net assignments are unchanged from the circuit JSON (generated/power/schematic/power.json, generated/mcu/schematic/mcu.json).
- Emitter: tools/label_emitter.py; each sheet generate.py builds the JSON as before, then emits the label-style schematic. Full project assembled by tools/join_sheets.py.
- VBAT_ADC and 5V_EN are global labels on both power and mcu sheets, so they now join across the two sheets (previously local labels on MCU only: ERC isolated_pin_label).
- PWR_FLAG kept on VDDA (#FLG22, MCU sheet, fed through FB1). The redundant MCU flags on +3V3/GND/+5V are dropped in the joined project because the power sheet supplies those rails.
- Removed the unconnected +3V3/GND labels that had been left on the lora, storage and sensors sheets (they were the stubs of dropped temporary PWR_FLAGs).
- Full-project ERC: 0 errors, 3 warnings (lib_symbol_mismatch MMBT3904 vs stock lib; 2x pin_to_pin Bidirectional/Power output on GND caused by the PWR_FLAG on GND).
- Standalone ERC: power 0 violations; mcu 0 errors, 20 warnings (19 isolated_pin_label for signals that connect on other sheets + MMBT3904 mismatch).
- Netlist review with every net and its connected pins: docs/netlist_review.md. Geometry audit (tools/geom_audit.py): no overlaps, no pin collisions.