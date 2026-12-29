# CanSat Telemetry Board

A compact CanSat telemetry board with LoRa radio, environmental and motion sensing, and two independent storage devices, powered by a single Li-ion cell.

Designed for the **OpenEDA Challenge by BoltzPCB and Boltzmann Labs**, Space Electronics theme.

> **Status: design only.** The board has not been manufactured, assembled or tested, and no firmware is included.

## Problem statement

> Design a schematic for a CanSat telemetry board with a 3.7 V/2,000 mAh battery, 5 V/3.3 V regulation, temperature, pressure and IMU sensors, LoRa communication and redundant storage.

## Features

| Area | Implementation |
|---|---|
| Microcontroller | STM32L476 |
| Radio | E22-900M22S LoRa module, intended for 865-867 MHz, with antenna connector |
| Sensors | BME280 (temperature, pressure), ICM-42670-P (IMU) |
| Storage | W25Q128JV SPI flash and microSD, on separate SPI buses |
| Battery | Single Li-ion cell, 2,000 mAh, with USB-C charging (MCP73831) |
| Protection | DW01A with FS8205A, and a TVS on the USB supply |
| Power rails | 3.3 V (AP2112K linear regulator), 5 V (MT3608 boost with load switch) |
| Interfaces | SWD, UART, I2C and expansion headers |
| Indicators | Status LEDs, buzzer, test points |

## Block diagram

```mermaid
flowchart LR
    USB[USB-C] --> CHG[Charger]
    CHG --> BAT[Li-ion cell and protection]
    BAT --> SW[Power switch]
    SW --> LDO[3.3 V regulator]
    SW --> BOOST[5 V boost and load switch]
    LDO --> MCU[STM32L476]
    BOOST --> EXP[Expansion header]
    MCU -- SPI1 --> LORA[LoRa module]
    MCU -- SPI2 --> SD[microSD]
    MCU -- SPI3 --> FLASH[SPI flash]
    MCU -- I2C1 --> SENS[BME280 and IMU]
```

## PCB

- 58 mm octagonal outline with four M2.5 mounting holes, sized for a 66 mm CanSat
- 4 layers, 1.6 mm: signal, ground plane, 3.3 V plane, signal
- Components on both sides
- Design rules: 0.15 mm minimum track and clearance, 0.4 mm / 0.2 mm smallest via (confirm with your fabricator)

## Board views

| Top | Bottom |
|---|---|
| ![Top](docs/images/pcb_top.png) | ![Bottom](docs/images/pcb_bottom.png) |

## Schematics

[Full schematic (PDF)](docs/cansat_schematic.pdf)

### Lora

![Lora](docs/images/cansat-Lora.svg)

### Mcu

![Mcu](docs/images/cansat-Mcu.svg)

### Power

![Power](docs/images/cansat-Power.svg)

### Sensors

![Sensors](docs/images/cansat-Sensors.svg)

### Storage

![Storage](docs/images/cansat-Storage.svg)

## Verification

| Check | Result |
|---|---|
| Schematic ERC | 0 errors, 3 warnings |
| PCB DRC | 0 violations |
| Unconnected items | 0 |
| Schematic parity | 184 notices (library naming, unused pins, datasheet fields, mounting holes) |

### Simulations

These use simplified models. See [simulation/summary.md](simulation/summary.md).

| Test | Result |
|---|---|
| Battery sense divider | 1.700 V at the ADC for a 4.2 V cell, 2.5 uA drain |
| 3.3 V rail, 5 mA to 313 mA step | 128 mV droop (ideal source and resistor model) |
| 5 V boost feedback divider | 4.992 V setpoint (switching converter not simulated) |
| I2C rise time, 4.7k pull-ups | Within 300 ns up to about 75 pF bus capacitance |

## Repository layout

| Folder | Contents |
|---|---|
| `full/` | KiCad project: open `cansat.kicad_pro` |
| `lib/` | Custom symbols and footprint |
| `docs/` | [Design document](docs/design_document.md), [power budget](docs/power_budget.md), [PCB notes](docs/pcb_notes.md) |
| `simulation/` | Scripts, netlists, results and plots |

## Tools

Agent-EDA, KiCad 10, ngspice and Python. Final PCB routing used Freerouting, with some small KiCad scripts for adjustments.

## Limitations

- The E22 footprint pad size is an assumption. Check it against the manufacturer's land pattern.
- The antenna track impedance is calculated, not confirmed by a fabricator or measured.
- The IMU's reserved pins need checking against the datasheet.
- The D1 diode part number is inconsistent (SS32 and SS34) and must be settled before ordering.
- VBAT_SYS is routed at 0.3 mm. Verify it against the peak current.
- Storage redundancy depends on firmware writing data to both devices.
- A 2x5 ribbon plug does not fit the SWD header inside the can. Use individual jumper sockets.
- Insert the microSD card before fitting the board into the can.
- No radio regulatory compliance is claimed.
