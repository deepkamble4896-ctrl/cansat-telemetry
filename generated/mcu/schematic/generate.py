"""CanSat MCU sheet - circuit_synth. Run with the kicad_schematic_generate python."""

import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

os.environ["KICAD_SYMBOL_DIR"] = r"D:\00ddk\00EDA PCB\share\kicad\symbols"
KICAD_CLI = shutil.which("kicad-cli") or r"D:\00ddk\00EDA PCB\bin\kicad-cli.exe"

from circuit_synth import Component, Net, circuit
from circuit_synth.kicad.sch_gen.main_generator import SchematicGenerator

# STM32L476RG LQFP64: pin number -> net
MCU_PINS = {
    1: "+3V3", 3: "OSC32_IN", 4: "OSC32_OUT", 7: "NRST", 12: "GND", 13: "VDDA",
    14: "VBAT_ADC", 15: "LORA_RXEN", 16: "LORA_NRST", 17: "LORA_DIO1",
    18: "GND", 19: "+3V3", 20: "CS_LORA", 21: "LORA_SCK", 22: "LORA_MISO",
    23: "LORA_MOSI", 26: "LORA_BUSY", 27: "SD_DETECT", 29: "EXP_TX",
    30: "EXP_RX", 31: "GND", 32: "+3V3", 33: "CS_SD", 34: "SD_SCK",
    35: "SD_MISO", 36: "SD_MOSI", 39: "LED_ACT", 40: "CS_FLASH",
    42: "DBG_TX", 43: "DBG_RX", 46: "SWDIO", 47: "GND", 48: "+3V3",
    49: "SWCLK", 51: "FLASH_SCK", 52: "FLASH_MISO", 53: "FLASH_MOSI",
    54: "LED_FLT", 55: "IMU_INT", 56: "BUZZER", 58: "I2C1_SCL",
    59: "I2C1_SDA", 60: "BOOT0", 61: "5V_EN", 63: "GND", 64: "+3V3",
}
# Deliberately unused pins: only these get "no connect" marks
UNUSED = {"U1": [2, 5, 6, 8, 9, 10, 11, 24, 25, 28, 37, 38, 41, 44, 45, 50, 57, 62],
          "J4": [6, 7, 8]}

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"


@circuit(name="mcu")
def build():
    nets = {}

    def net(name):
        if name not in nets:
            nets[name] = Net(name)
        return nets[name]

    def part(symbol, ref, value, footprint, pins):
        c = Component(symbol=symbol, ref=ref, value=value, footprint=footprint)
        for pin, name in pins.items():
            c[str(pin)] += net(name)
        return c

    def res(ref, value, a, b):
        part("Device:R", ref, value, R0603, {1: a, 2: b})

    def cap(ref, value, a, b="GND"):
        part("Device:C", ref, value, C0603, {1: a, 2: b})

    part("MCU_ST_STM32L4:STM32L476RGTx", "U1", "STM32L476RGT6",
         "Package_QFP:LQFP-64_10x10mm_P0.5mm", MCU_PINS)

    # Decoupling: VDD x3, VDDUSB, VBAT, bulk
    for ref in ("C20", "C21", "C22", "C23", "C24"):
        cap(ref, "100nF", "+3V3")
    cap("C25", "4.7uF", "+3V3")
    part("Device:FerriteBead_Small", "FB1", "600R@100MHz",
         "Inductor_SMD:L_0603_1608Metric", {1: "+3V3", 2: "VDDA"})
    cap("C26", "1uF", "VDDA")
    cap("C27", "10nF", "VDDA")

    # Reset and boot
    cap("C28", "100nF", "NRST")
    res("R20", "100k", "BOOT0", "GND")
    part("Connector:TestPoint", "TP1", "BOOT0",
         "TestPoint:TestPoint_Pad_D1.5mm", {1: "BOOT0"})

    # RTC crystal (load caps assume a crystal with CL about 7 pF)
    part("Device:Crystal", "Y1", "32.768kHz",
         "Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm", {1: "OSC32_IN", 2: "OSC32_OUT"})
    cap("C29", "10pF", "OSC32_IN")
    cap("C30", "10pF", "OSC32_OUT")

    # Chip selects stay high during reset
    res("R21", "10k", "+3V3", "CS_LORA")
    res("R22", "10k", "+3V3", "CS_SD")
    res("R23", "10k", "+3V3", "CS_FLASH")

    # SWD (Cortex 10-pin order, 2.54 mm header)
    part("Connector_Generic:Conn_02x05_Odd_Even", "J4", "SWD",
         "Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical",
         {1: "+3V3", 2: "SWDIO", 3: "GND", 4: "SWCLK", 5: "GND", 9: "GND", 10: "NRST"})
    part("Connector_Generic:Conn_01x04", "J5", "UART",
         "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
         {1: "+3V3", 2: "DBG_TX", 3: "DBG_RX", 4: "GND"})
    part("Connector_Generic:Conn_01x05", "J7", "EXPANSION",
         "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
         {1: "+5V", 2: "+3V3", 3: "EXP_TX", 4: "EXP_RX", 5: "GND"})
    # I2C expansion header (shared I2C1 bus)
    part("Connector_Generic:Conn_01x04", "J8", "I2C",
         "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
         {1: "+3V3", 2: "GND", 3: "I2C1_SCL", 4: "I2C1_SDA"})

    # Test points on the MCU-side buses
    for ref, name in (("TP7", "I2C1_SCL"), ("TP8", "I2C1_SDA"),
                      ("TP9", "DBG_TX"), ("TP10", "DBG_RX")):
        part("Connector:TestPoint", ref, name,
             "TestPoint:TestPoint_Pad_D1.5mm", {1: name})

    # Status LEDs (pin 1 = K, pin 2 = A)
    for led, r, signal, mid in (("LED3", "R24", "LED_ACT", "LED3_A"),
                                ("LED4", "R25", "LED_FLT", "LED4_A")):
        res(r, "1k", signal, mid)
        part("Device:LED", led, signal, "LED_SMD:LED_0603_1608Metric",
             {1: "GND", 2: mid})

    # Buzzer driver: MMBT3904 symbol has the SOT-23 S8050 pin order (1=B 2=E 3=C)
    res("R26", "1k", "BUZZER", "BUZ_B")
    res("R27", "10k", "BUZ_B", "GND")
    part("Transistor_BJT:MMBT3904", "Q4", "S8050",
         "Package_TO_SOT_SMD:SOT-23", {1: "BUZ_B", 2: "GND", 3: "BUZ_C"})
    part("Device:Buzzer", "BZ1", "Passive piezo",
         "Buzzer_Beeper:Buzzer_12x9.5RM7.6", {1: "+3V3", 2: "BUZ_C"})
    res("R28", "1k", "+3V3", "BUZ_C")

    # PWR_FLAGs so this sheet passes ERC on its own
    for ref, name in (("#FLG20", "+3V3"), ("#FLG21", "GND"),
                      ("#FLG22", "VDDA"), ("#FLG23", "+5V")):
        flag = Component(symbol="power:PWR_FLAG", ref=ref, value="PWR_FLAG")
        flag["1"] += net(name)


def erc(sch, rpt):
    subprocess.run([KICAD_CLI, "sch", "erc", "-o", str(rpt), str(sch)], check=True)
    return rpt.read_text(encoding="utf-8")


def mark_unused(sch, report):
    found = re.findall(
        r"@\(([\d.]+) mm, ([\d.]+) mm\): Symbol (\w+) Pin (\w+) \[", report)
    marks = "".join(
        f'(no_connect (at {x} {y}) (uuid "{uuid.uuid4()}"))\n'
        for x, y, ref, pin in set(found)
        if pin.isdigit() and int(pin) in UNUSED.get(ref, []))
    if marks:
        text = sch.read_text(encoding="utf-8")
        end = text.rindex(")")
        sch.write_text(text[:end] + marks + text[end:], encoding="utf-8")


def main():
    out = Path(__file__).resolve().parent
    design = build()
    json_path = out / "mcu.json"
    design.generate_json_netlist(str(json_path))

    # Connectivity comes from mcu.json (unchanged parts/values/pins). The drawing is
    # emitted with short pin stubs + global net labels instead of long wires, and the
    # no-connect markers are written from the netlist instead of hand-editing the sheet.
    sys.path.insert(0, str(out.parents[2] / "tools"))
    from label_emitter import emit, parse, dump, kids

    symbols_ref = out / "lib_symbols.sexp"   # pristine lib_symbols source
    if not symbols_ref.exists():
        result = SchematicGenerator(str(out.parent), out.name).generate_project(
            json_file=str(json_path),
            force_regenerate=True,
            generate_pcb=False,
            placement_algorithm="hierarchical",
            schematic_placement_config={"route_wires": True},
        )
        if not result.get("success", True):
            raise RuntimeError(result.get("error", "KiCad generation failed"))
        sch = out / f"{out.name}.kicad_sch"
        rpt = out.parents[2] / "erc_mcu.rpt"
        mark_unused(sch, erc(sch, rpt))       # first pass only: park the NC markers
        node = parse(sch.read_text(encoding="utf-8"))
        symbols_ref.write_text(dump(kids(node, "lib_symbols")[0]), encoding="utf-8")

    sch = out / f"{out.name}.kicad_sch"
    info = emit(str(json_path), str(symbols_ref), str(sch), "CanSat - MCU")

    # The emitter no-connects every unconnected pin; confirm that set is exactly UNUSED.
    data = json.loads(json_path.read_text(encoding="utf-8"))
    connected = set()
    for net in data["nets"].values():
        for node in net["nodes"]:
            connected.add((node["component"], str(node["pin"]["number"])))
    all_pins = set()
    for ref, comp in data["components"].items():
        for pin in comp.get("pins", []):
            all_pins.add((ref, str(pin["pin_id"])))
    expected = {(ref, str(n)) for ref, nums in UNUSED.items() for n in nums}
    nc_expected = {(r, p) for r, p in all_pins - connected}
    if nc_expected != expected:
        print("WARNING: no-connect set differs from UNUSED:", sorted(nc_expected ^ expected))
    print("GENERATED OK:", json_path, info, "no-connects:", len(nc_expected))


if __name__ == "__main__":
    main()
