"""
CanSat Power sheet - circuit_synth generate.py
Run with the kicad_schematic_generate plugin environment (python + circuit_synth).

Power chain (docs/stage1_plan.md + docs/stage2_decisions.md):
  USB-C (J1, 5.1k Rd pulldowns) -> VBUS
  VBUS -> U8 MCP73831-2-OT charger (PROG=2k -> 500mA, STAT -> CHG LED)
  VBAT -> cell J6 (JST-PH 2P)
  Protection: U9 DW01A + Q1 FS8205A back-to-back N-FETs, 1k CS shunt
  Reverse-polarity FET: Q3 AO3401A (S=system, D=cell P-, G->100k->GND)
  Main switch: SW1 DPDT slide (JS202011CQN): pole1 = BATT+/VBAT_SYS path,
               pole2 = BATT-/PROT_N path
  Rails: +3V3 = U6 AP2112K-3.3 (LDO); +5V = U7 MT3608 boost (4.7uH, SS34,
         FB 73.2k/10k) through load switch Q5 AO3401A driven by Q6 2N7002
         from 5V_EN (100k gate pullup to boost output)
  Battery sense: VBAT_SYS -R14 1M-> VBAT_ADC -R15 680k-> GND (+100nF)
"""

import os
import sys
from pathlib import Path

# Library paths BEFORE importing circuit_synth (stock symbols + project custom lib)
os.environ["KICAD_SYMBOL_DIR"] = (
    r"D:\00ddk\00EDA PCB\share\kicad\symbols;D:\eda_projects\cansat\lib"
)

from circuit_synth import Component, Net, circuit
from circuit_synth.kicad.sch_gen.main_generator import SchematicGenerator


@circuit(name="power")
def build():
    # ---- nets -------------------------------------------------------------
    gnd = Net("GND")
    vbus = Net("VBUS")
    v3v3 = Net("+3V3")
    v5 = Net("+5V")
    batt_p = Net("BATT_P")          # cell positive (charger + cell + gate pullups)
    batt_n = Net("BATT_N")          # cell negative (FS8205A S1 side + DW01A GND)
    prot_n = gnd          # FS8205A S2 side (protected negative, pre-switch)
    vbat_sys = Net("VBAT_SYS")      # post-switch system battery node
    vbat_sw = Net("VBAT_SW")        # SW1 pole1 throw -> Q3 drain
    vcc_dw = Net("VCC_DW")          # DW01A VCC after 470R
    cs_dw = Net("CS_DW")            # DW01A CS after 1k shunt
    g1_drv = Net("G1_DRV")          # DW01A OD -> FS8205A G1 (discharge FET)
    g2_drv = Net("G2_DRV")          # DW01A OC -> FS8205A G2 (charge FET)
    bat_mid = Net("BAT_MID")        # FS8205A common drains (S1-S2 tie)
    iprog = Net("IPROG")            # charger PROG pin
    chg_led_a = Net("CHG_LED_A")    # charge LED anode node
    chg_stat = Net("CHG_STAT")      # charger STAT -> charge LED cathode
    pwr_led_a = Net("PWR_LED_A")    # power LED anode node
    cc1_rd = Net("CC1_RD")          # USB-C CC1 pulldown
    cc2_rd = Net("CC2_RD")          # USB-C CC2 pulldown
    sw_x = Net("SW_X")              # boost switch node (L1 / MT3608 SW / SS34 A)
    fb_node = Net("FB_NODE")        # boost FB divider midpoint
    q3_g = Net("Q3_G")              # reverse-protection FET gate
    ls_g = Net("LS_G")              # load-switch level shifter gate
    ls_gate = Net("LS_GATE")        # load-switch P-FET gate node
    vbat_adc = Net("VBAT_ADC")      # battery sense node to MCU ADC
    en5 = Net("5V_EN")              # boost enable from MCU
    q7_g = Net("Q7_G")              # high-side switch Q7 gate (SW1.2)

    # ---- USB-C input ------------------------------------------------------
    j1 = Component(
        symbol="Connector:USB_C_Receptacle_USB2.0_16P",
        ref="J1",
        value="USB-C 16P",
        footprint="Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
    )
    j1["A1"] += gnd
    j1["A12"] += gnd
    j1["B1"] += gnd
    j1["B12"] += gnd
    j1["SH"] += gnd
    j1["A4"] += vbus
    j1["A9"] += vbus
    j1["B4"] += vbus
    j1["B9"] += vbus
    j1["A5"] += cc1_rd
    j1["B5"] += cc2_rd
    # D+/D- (A6,A7,B6,B7) and SBU (A8,B8) intentionally unconnected: charge-only port

    r1 = Component(symbol="Device:R", ref="R1", value="5.1k",
                   footprint="Resistor_SMD:R_0603_1608Metric")
    r1["1"] += cc1_rd
    r1["2"] += gnd
    r2 = Component(symbol="Device:R", ref="R2", value="5.1k",
                   footprint="Resistor_SMD:R_0603_1608Metric")
    r2["1"] += cc2_rd
    r2["2"] += gnd

    c1 = Component(symbol="Device:C", ref="C1", value="10uF",
                   footprint="Capacitor_SMD:C_0805_2012Metric")
    c1["1"] += vbus
    c1["2"] += gnd
    c2 = Component(symbol="Device:C", ref="C2", value="100nF",
                   footprint="Capacitor_SMD:C_0603_1608Metric")
    c2["1"] += vbus
    c2["2"] += gnd

    # ---- charger U8 MCP73831-2-OT ----------------------------------------
    u8 = Component(symbol="Battery_Management:MCP73831-2-OT", ref="U8",
                   value="MCP73831-2-OT",
                   footprint="Package_TO_SOT_SMD:SOT-23-5")
    u8["1"] += chg_stat
    u8["2"] += gnd
    u8["3"] += batt_p
    u8["4"] += vbus
    u8["5"] += iprog

    r3 = Component(symbol="Device:R", ref="R3", value="2k",
                   footprint="Resistor_SMD:R_0603_1608Metric")
    r3["1"] += iprog
    r3["2"] += gnd

    r4 = Component(symbol="Device:R", ref="R4", value="470",
                   footprint="Resistor_SMD:R_0603_1608Metric")
    r4["1"] += vbus
    r4["2"] += chg_led_a
    led2 = Component(symbol="Device:LED", ref="LED2", value="LED",
                     footprint="LED_SMD:LED_0603_1608Metric")
    led2["1"] += chg_stat   # K
    led2["2"] += chg_led_a  # A

    # ---- battery connector J6 --------------------------------------------
    j6 = Component(symbol="Connector_Generic:Conn_01x02", ref="J6",
                   value="JST-PH 2P",
                   footprint="Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal")
    cell_p = Net("CELL_P")
    j6["1"] += cell_p
    j6["2"] += batt_n

    c14 = Component(symbol="Device:C", ref="C14", value="10uF",
                    footprint="Capacitor_SMD:C_0805_2012Metric")
    c14["1"] += batt_p
    c14["2"] += gnd

    # ---- protection: U9 DW01A + Q1 FS8205A -------------------------------
    u9 = Component(symbol="Battery_Management:DW01A", ref="U9", value="DW01A",
                   footprint="Package_TO_SOT_SMD:SOT-23-6")
    u9["1"] += g1_drv   # OD -> discharge FET gate
    u9["2"] += cs_dw    # CS
    u9["3"] += g2_drv   # OC -> charge FET gate
    # u9["4"] TD left unconnected (no_connect in symbol)
    u9["5"] += vcc_dw
    u9["6"] += batt_n   # DW01A ground is cell negative

    q1 = Component(symbol="CanSat:FS8205A", ref="Q1", value="FS8205A",
                   footprint="Package_SO:TSSOP-8_4.4x3mm_P0.65mm")
    q1["1"] += bat_mid  # D12
    q1["8"] += bat_mid  # D12
    q1["2"] += batt_n   # S1
    q1["3"] += batt_n   # S1
    q1["6"] += prot_n   # S2
    q1["7"] += prot_n   # S2
    q1["4"] += g1_drv   # G1
    q1["5"] += g2_drv   # G2

    r6 = Component(symbol="Device:R", ref="R6", value="470",
                   footprint="Resistor_SMD:R_0603_1608Metric")
    r6["1"] += batt_p
    r6["2"] += vcc_dw
    r7 = Component(symbol="Device:R", ref="R7", value="1k",
                   footprint="Resistor_SMD:R_0603_1608Metric")
    r7["1"] += prot_n
    r7["2"] += cs_dw
    c3 = Component(symbol="Device:C", ref="C3", value="100nF",
                   footprint="Capacitor_SMD:C_0603_1608Metric")
    c3["1"] += vcc_dw
    c3["2"] += batt_n

    # ---- reverse-polarity FET Q3 (AO3401A) --------------------------------
    q3 = Component(symbol="Transistor_FET:AO3401A", ref="Q3", value="AO3401A",
                   footprint="Package_TO_SOT_SMD:SOT-23")
    q3["1"] += q3_g     # G
    q3["2"] += batt_p # S (system side)
    q3["3"] += cell_p  # D (toward switch pole 1)
    r10 = Component(symbol="Device:R", ref="R10", value="100k",
                    footprint="Resistor_SMD:R_0603_1608Metric")
    r10["1"] += q3_g
    r10["2"] += batt_n     # gate to system ground (P-) -> FET on

    # ---- main switch SW1 (DPDT slide, JS202011CQN) ------------------------
    # SW1 now only switches the gate of the high-side P-FET Q7; it carries no
    # battery current. Pole 1 is used (2 = gate, 1 = GND); pins 3-6 are unconnected.
    sw1 = Component(symbol="Switch:SW_Slide_DPDT", ref="SW1",
                    value="JS202011CQN",
                    footprint="Button_Switch_THT:SW_CK_JS202011CQN_DPDT_Straight")
    sw1["2"] += q7_g      # pole1 common B -> Q7 gate
    sw1["1"] += gnd       # pole1 throw A -> GND (gate low = Q7 on)
    # sw1["3"], sw1["4"], sw1["5"], sw1["6"] left unconnected (no-connect)

    # ---- high-side battery switch Q7 (AO3401A P-channel) ------------------
    # S = BATT_P, D = VBAT_SYS, 100k gate-to-source keeps Q7 off with SW1 open
    q7 = Component(symbol="Transistor_FET:AO3401A", ref="Q7", value="AO3401A",
                   footprint="Package_TO_SOT_SMD:SOT-23")
    q7["1"] += q7_g       # G
    q7["2"] += batt_p     # S
    q7["3"] += vbat_sys   # D
    r18 = Component(symbol="Device:R", ref="R18", value="100k",
                    footprint="Resistor_SMD:R_0603_1608Metric")
    r18["1"] += q7_g
    r18["2"] += batt_p    # gate pull-up to source

    # ---- 3.3 V rail: U6 AP2112K-3.3 ---------------------------------------
    u6 = Component(symbol="Regulator_Linear:AP2112K-3.3", ref="U6",
                   value="AP2112K-3.3",
                   footprint="Package_TO_SOT_SMD:SOT-23-5")
    u6["1"] += vbat_sys  # VIN
    u6["2"] += gnd
    u6["3"] += vbat_sys  # EN tied to VIN (always on)
    # u6["4"] NC unconnected
    u6["5"] += v3v3      # VOUT

    c4 = Component(symbol="Device:C", ref="C4", value="10uF",
                   footprint="Capacitor_SMD:C_0805_2012Metric")
    c4["1"] += vbat_sys
    c4["2"] += gnd
    c5 = Component(symbol="Device:C", ref="C5", value="100nF",
                   footprint="Capacitor_SMD:C_0603_1608Metric")
    c5["1"] += vbat_sys
    c5["2"] += gnd
    c8 = Component(symbol="Device:C", ref="C8", value="10uF",
                   footprint="Capacitor_SMD:C_0805_2012Metric")
    c8["1"] += v3v3
    c8["2"] += gnd
    c9 = Component(symbol="Device:C", ref="C9", value="100nF",
                   footprint="Capacitor_SMD:C_0603_1608Metric")
    c9["1"] += v3v3
    c9["2"] += gnd

    # ---- 5 V boost U7 MT3608 + load switch ---------------------------------
    u7 = Component(symbol="Regulator_Switching:MT3608", ref="U7", value="MT3608",
                   footprint="Package_TO_SOT_SMD:SOT-23-6")
    u7["1"] += sw_x      # SW
    u7["2"] += gnd
    u7["3"] += fb_node   # FB
    u7["4"] += en5       # EN
    u7["5"] += vbat_sys  # IN
    # u7["6"] NC unconnected

    l1 = Component(symbol="Device:L", ref="L1", value="4.7uH",
                   footprint="Inductor_SMD:L_2512_6332Metric_Pad1.52x3.35mm_HandSolder")
    l1["1"] += vbat_sys
    l1["2"] += sw_x

    b5_out = Net("B5_OUT")  # boost output (before load switch)

    d1 = Component(symbol="Diode:SS34", ref="D1", value="SS34",
                   footprint="Diode_SMD:D_SMA")
    d1["1"] += b5_out      # A (anode at switch node)
    d1["2"] += sw_x    # K (cathode to boost output)

    r16 = Component(symbol="Device:R", ref="R16", value="73.2k",
                    footprint="Resistor_SMD:R_0603_1608Metric")
    r16["1"] += b5_out
    r16["2"] += fb_node
    r17 = Component(symbol="Device:R", ref="R17", value="10k",
                    footprint="Resistor_SMD:R_0603_1608Metric")
    r17["1"] += fb_node
    r17["2"] += gnd

    c10 = Component(symbol="Device:C", ref="C10", value="22uF",
                    footprint="Capacitor_SMD:C_0805_2012Metric")
    c10["1"] += b5_out
    c10["2"] += gnd
    c11 = Component(symbol="Device:C", ref="C11", value="100nF",
                    footprint="Capacitor_SMD:C_0603_1608Metric")
    c11["1"] += b5_out
    c11["2"] += gnd
    c6 = Component(symbol="Device:C", ref="C6", value="10uF",
                   footprint="Capacitor_SMD:C_0805_2012Metric")
    c6["1"] += vbat_sys  # boost input bulk
    c6["2"] += gnd
    c7 = Component(symbol="Device:C", ref="C7", value="100nF",
                   footprint="Capacitor_SMD:C_0603_1608Metric")
    c7["1"] += vbat_sys  # boost input HF
    c7["2"] += gnd

    # load switch: Q6 2N7002 level shifter + Q5 AO3401A pass P... (N-FET low side? no:)
    # Q5 AO3401A (P-channel) high-side: S=B5_OUT, D=+5V, G pulled up to S by R13;
    # Q6 2N7002 pulls G low when 5V_EN high -> Q5 on.
    q6 = Component(symbol="Transistor_FET:2N7002", ref="Q6", value="2N7002",
                   footprint="Package_TO_SOT_SMD:SOT-23")
    q6["1"] += ls_g
    q6["2"] += gnd
    q6["3"] += ls_gate

    q5 = Component(symbol="Transistor_FET:AO3401A", ref="Q5", value="AO3401A",
                   footprint="Package_TO_SOT_SMD:SOT-23")
    q5["1"] += ls_gate   # G
    q5["2"] += b5_out    # S
    q5["3"] += v5        # D -> +5V rail

    r11 = Component(symbol="Device:R", ref="R11", value="10k",
                    footprint="Resistor_SMD:R_0603_1608Metric")
    r11["1"] += en5
    r11["2"] += gnd      # default OFF pulldown

    r12 = Component(symbol="Device:R", ref="R12", value="1k",
                    footprint="Resistor_SMD:R_0603_1608Metric")
    r12["1"] += en5
    r12["2"] += ls_g

    r13 = Component(symbol="Device:R", ref="R13", value="100k",
                    footprint="Resistor_SMD:R_0603_1608Metric")
    r13["1"] += ls_gate
    r13["2"] += b5_out   # gate pullup to source -> Q5 off by default

    c12 = Component(symbol="Device:C", ref="C12", value="10uF",
                    footprint="Capacitor_SMD:C_0805_2012Metric")
    c12["1"] += v5
    c12["2"] += gnd

    # ---- power LED ---------------------------------------------------------
    r5 = Component(symbol="Device:R", ref="R5", value="470",
                   footprint="Resistor_SMD:R_0603_1608Metric")
    r5["1"] += vbat_sys
    r5["2"] += pwr_led_a
    led1 = Component(symbol="Device:LED", ref="LED1", value="LED",
                     footprint="LED_SMD:LED_0603_1608Metric")
    led1["1"] += gnd       # K
    led1["2"] += pwr_led_a # A

    # ---- battery voltage divider ------------------------------------------
    r14 = Component(symbol="Device:R", ref="R14", value="1M",
                    footprint="Resistor_SMD:R_0603_1608Metric")
    r14["1"] += vbat_sys
    r14["2"] += vbat_adc
    r15 = Component(symbol="Device:R", ref="R15", value="680k",
                    footprint="Resistor_SMD:R_0603_1608Metric")
    r15["1"] += vbat_adc
    r15["2"] += gnd
    c13 = Component(symbol="Device:C", ref="C13", value="100nF",
                    footprint="Capacitor_SMD:C_0603_1608Metric")
    c13["1"] += vbat_adc
    c13["2"] += gnd

    # ---- VBUS TVS: SMAJ5.0A unidirectional, 5 V standoff -------------------
    d2 = Component(symbol="Diode:SMAJ5.0A", ref="D2", value="SMAJ5.0A",
                   footprint="Diode_SMD:D_SMA")
    d2["1"] += vbus      # K (cathode) to VBUS
    d2["2"] += gnd       # A to GND

    # ---- test points on the power rails ------------------------------------
    for ref, netname, net in (("TP2", "BATT_P", batt_p), ("TP3", "VBAT_SYS", vbat_sys),
                              ("TP4", "+3V3", v3v3), ("TP5", "+5V", v5),
                              ("TP6", "GND", gnd)):
        tp = Component(symbol="Connector:TestPoint", ref=ref, value=netname,
                       footprint="TestPoint:TestPoint_Pad_D1.5mm")
        tp["1"] += net

    # ---- PWR_FLAGs: externally supplied / passive-driven rails ------------
    for ref, net in (("#FLG01", gnd), ("#FLG02", vbus), ("#FLG03", vcc_dw),
                     ("#FLG04", batt_n), ("#FLG05", vbat_sys), ("#FLG06", v5)):
        flag = Component(symbol="power:PWR_FLAG", ref=ref, value="PWR_FLAG")
        flag["1"] += net


def main():
    out = Path(__file__).resolve().parent
    design = build()
    json_path = out / "power.json"
    design.generate_json_netlist(str(json_path))

    # Connectivity comes from power.json (unchanged parts/values/pins). The drawing
    # is emitted with short pin stubs + global net labels instead of long wires.
    sys.path.insert(0, str(out.parents[2] / "tools"))
    from label_emitter import emit, parse, dump, kids

    symbols_ref = out / "lib_symbols.sexp"   # pristine lib_symbols source
    if not symbols_ref.exists():
        # first run after a fresh checkout: run the plugin generator once to obtain
        # the flattened lib_symbols block, then keep it as the symbol reference
        result = SchematicGenerator(str(out.parent), out.name).generate_project(
            json_file=str(json_path),
            force_regenerate=True,
            generate_pcb=False,
            placement_algorithm="hierarchical",
            schematic_placement_config={"route_wires": True},
        )
        if not result.get("success", True):
            raise RuntimeError(result.get("error", "KiCad generation failed"))
        node = parse((out / f"{out.name}.kicad_sch").read_text(encoding="utf-8"))
        symbols_ref.write_text(dump(kids(node, "lib_symbols")[0]), encoding="utf-8")

    sch = out / f"{out.name}.kicad_sch"
    info = emit(str(json_path), str(symbols_ref), str(sch), "CanSat - Power")
    print("GENERATED OK:", json_path, info)


if __name__ == "__main__":
    main()