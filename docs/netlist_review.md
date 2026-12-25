# CanSat full-project netlist (net -> connected pins)

Source: kicad-cli sch export netlist --format kicadsexpr full/cansat.kicad_sch (current).
Pin format: REF.pin(pinfunction). Power-flag markers (PWR_FLAG, ref #FLG*) are not in the exported netlist.

## +3V3  (53 pins)
BZ1.1[+_1], C20.1, C21.1, C22.1, C23.1, C24.1, C25.1, C301.1, C302.1, C303.1, C401.1, C402.1, C403.1, C501.1, C502.1, C503.1, C504.1, C505.1, C8.1, C9.1, FB1.1, J4.1[Pin_1_1], J401.4[VDD_4], J5.1[Pin_1_1], J7.2[Pin_2_2], J8.1[Pin_1_1], R21.1, R22.1, R23.1, R28.1, R401.1, R402.1, R403.1, R404.1, R405.1, R406.1, R501.1, R502.1, TP4.1[1_1], U1.1[VBAT_1], U1.19[VDD_19], U1.32[VDD_32], U1.48[VDDUSB_48], U1.64[VDD_64], U301.9[VCC_9], U401.8[VCC_8], U501.2[CSB_2], U501.6[VDDIO_6], U501.8[VDD_8], U502.12[AP_CS_12], U502.5[VDDIO_5], U502.8[VDD_8], U6.5[VOUT_5]

## +5V  (4 pins)
C12.1, J7.1[Pin_1_1], Q5.3[D_3], TP5.1[1_1]

## 5V_EN  (4 pins)
R11.1, R12.1, U1.61[PB8_61], U7.4[EN_4]

## B5_OUT  (6 pins)
C10.1, C11.1, D1.1[K_1], Q5.2[S_2], R13.2, R16.1

## BATT_N  (6 pins)
C3.2, J6.2[Pin_2_2], Q1.2[S1_2], Q1.3[S1_3], R10.2, U9.6[GND_6]

## BATT_P  (7 pins)
C14.1, Q3.2[S_2], Q7.2[S_2], R18.2, R6.1, TP2.1[1_1], U8.3[V_{BAT}_3]

## BAT_MID  (2 pins)
Q1.1[D12_1], Q1.8[D12_8]

## BOOT0  (3 pins)
R20.1, TP1.1[1_1], U1.60[BOOT0_60]

## BUZZER  (2 pins)
R26.1, U1.56[PB4_56]

## BUZ_B  (3 pins)
Q4.1[B_1], R26.2, R27.1

## BUZ_C  (3 pins)
BZ1.2[-_2], Q4.3[C_3], R28.2

## CC1_RD  (2 pins)
J1.A5[CC1_A5], R1.1

## CC2_RD  (2 pins)
J1.B5[CC2_B5], R2.1

## CELL_P  (2 pins)
J6.1[Pin_1_1], Q3.3[D_3]

## CHG_LED_A  (2 pins)
LED2.2[A_2], R4.2

## CHG_STAT  (2 pins)
LED2.1[K_1], U8.1[STAT_1]

## CS_DW  (2 pins)
R7.2, U9.2[CS_2]

## CS_FLASH  (3 pins)
R23.2, U1.40[PC9_40], U401.1[~{CS}_1]

## CS_LORA  (3 pins)
R21.2, U1.20[PA4_20], U301.19[NSS_19]

## CS_SD  (3 pins)
J401.2[DAT3/CD_2], R22.2, U1.33[PB12_33]

## DBG_RX  (3 pins)
J5.3[Pin_3_3], TP10.1[1_1], U1.43[PA10_43]

## DBG_TX  (3 pins)
J5.2[Pin_2_2], TP9.1[1_1], U1.42[PA9_42]

## EXP_RX  (2 pins)
J7.4[Pin_4_4], U1.30[PB11_30]

## EXP_TX  (2 pins)
J7.3[Pin_3_3], U1.29[PB10_29]

## FB_NODE  (3 pins)
R16.2, R17.1, U7.3[FB_3]

## FLASH_HOLD  (2 pins)
R402.2, U401.7[~{HOLD}/~{RESET}/IO_{3}_7]

## FLASH_MISO  (2 pins)
U1.52[PC11_52], U401.2[DO/IO_{1}_2]

## FLASH_MOSI  (2 pins)
U1.53[PC12_53], U401.5[DI/IO_{0}_5]

## FLASH_SCK  (2 pins)
U1.51[PC10_51], U401.6[CLK_6]

## FLASH_WP  (2 pins)
R401.2, U401.3[~{WP}/IO_{2}_3]

## G1_DRV  (2 pins)
Q1.4[G1_4], U9.1[OD_1]

## G2_DRV  (2 pins)
Q1.5[G2_5], U9.3[OC_3]

## GND  (96 pins)
C1.2, C10.2, C11.2, C12.2, C13.2, C14.2, C2.2, C20.2, C21.2, C22.2, C23.2, C24.2, C25.2, C26.2, C27.2, C28.2, C29.2, C30.2, C301.2, C302.2, C303.2, C304.2, C305.2, C4.2, C401.2, C402.2, C403.2, C5.2, C501.2, C502.2, C503.2, C504.2, C505.2, C6.2, C7.2, C8.2, C9.2, D2.2[A2_2], J1.A1[GND_A1], J1.A12[GND_A12], J1.B1[GND_B1], J1.B12[GND_B12], J1.SH[SHIELD_SH], J301.2[Ext_2], J4.3[Pin_3_3], J4.5[Pin_5_5], J4.9[Pin_9_9], J401.6[VSS_6], J401.9[DET_B_9], J401.SH[SHIELD_SH], J5.4[Pin_4_4], J7.5[Pin_5_5], J8.2[Pin_2_2], LED1.1[K_1], LED3.1[K_1], LED4.1[K_1], Q1.6[S2_6], Q1.7[S2_7], Q4.2[E_2], Q6.2[S_2], R1.2, R11.2, R15.2, R17.2, R2.2, R20.2, R27.2, R3.2, R7.1, SW1.1[A_1], TP6.1[1_1], U1.12[VSSA_12], U1.18[VSS_18], U1.31[VSS_31], U1.47[VSS_47], U1.63[VSS_63], U301.1[GND_1], U301.10[GND_10], U301.11[GND_11], U301.12[GND_12], U301.2[GND_2], U301.20[GND_20], U301.22[GND_22], U301.3[GND_3], U301.4[GND_4], U301.5[GND_5], U401.4[GND_4], U501.1[GND_1], U501.5[SDO_5], U501.7[GND_7], U502.1[AP_SDO/AD0_1], U502.6[GND_6], U502.7[FSYNC_7], U6.2[GND_2], U7.2[GND_2], U8.2[V_{SS}_2]

## I2C1_SCL  (6 pins)
J8.3[Pin_3_3], R501.2, TP7.1[1_1], U1.58[PB6_58], U501.4[SCK_4], U502.13[AP_SCL_13]

## I2C1_SDA  (6 pins)
J8.4[Pin_4_4], R502.2, TP8.1[1_1], U1.59[PB7_59], U501.3[SDI_3], U502.14[AP_SDA_14]

## IMU_INT  (2 pins)
U1.55[PB3_55], U502.4[INT1_4]

## IPROG  (2 pins)
R3.1, U8.5[PROG_5]

## LED3_A  (2 pins)
LED3.2[A_2], R24.2

## LED4_A  (2 pins)
LED4.2[A_2], R25.2

## LED_ACT  (2 pins)
R24.1, U1.39[PC8_39]

## LED_FLT  (2 pins)
R25.1, U1.54[PD2_54]

## LORA_ANT  (3 pins)
C305.1, J301.1[In_1], R302.2

## LORA_ANT_MOD  (3 pins)
C304.1, R302.1, U301.21[ANT_21]

## LORA_BUSY  (2 pins)
U1.26[PB0_26], U301.14[BUSY_14]

## LORA_DIO1  (2 pins)
U1.17[PA3_17], U301.13[DIO1_13]

## LORA_MISO  (2 pins)
U1.22[PA6_22], U301.16[MISO_16]

## LORA_MOSI  (2 pins)
U1.23[PA7_23], U301.17[MOSI_17]

## LORA_NRST  (2 pins)
U1.16[PA2_16], U301.15[NRST_15]

## LORA_RXEN  (2 pins)
U1.15[PA1_15], U301.6[RXEN_6]

## LORA_SCK  (2 pins)
U1.21[PA5_21], U301.18[SCK_18]

## LORA_TXEN  (2 pins)
U301.7[TXEN_7], U301.8[DIO2_8]

## LS_G  (2 pins)
Q6.1[G_1], R12.2

## LS_GATE  (3 pins)
Q5.1[G_1], Q6.3[D_3], R13.1

## NRST  (3 pins)
C28.1, J4.10[Pin_10_10], U1.7[NRST_7]

## OSC32_IN  (3 pins)
C29.1, U1.3[PC14_3], Y1.1[1_1]

## OSC32_OUT  (3 pins)
C30.1, U1.4[PC15_4], Y1.2[2_2]

## PWR_LED_A  (2 pins)
LED1.2[A_2], R5.2

## Q3_G  (2 pins)
Q3.1[G_1], R10.1

## Q7_G  (3 pins)
Q7.1[G_1], R18.1, SW1.2[B_2]

## SD_DAT1  (2 pins)
J401.8[DAT1_8], R403.2

## SD_DAT2  (2 pins)
J401.1[DAT2_1], R404.2

## SD_DETECT  (3 pins)
J401.10[DET_A_10], R406.2, U1.27[PB1_27]

## SD_MISO  (3 pins)
J401.7[DAT0_7], R405.2, U1.35[PB14_35]

## SD_MOSI  (2 pins)
J401.3[CMD_3], U1.36[PB15_36]

## SD_SCK  (2 pins)
J401.5[CLK_5], U1.34[PB13_34]

## SWCLK  (2 pins)
J4.4[Pin_4_4], U1.49[PA14_49]

## SWDIO  (2 pins)
J4.2[Pin_2_2], U1.46[PA13_46]

## SW_X  (3 pins)
D1.2[A_2], L1.2[2_2], U7.1[SW_1]

## VBAT_ADC  (4 pins)
C13.1, R14.2, R15.1, U1.14[PA0_14]

## VBAT_SYS  (12 pins)
C4.1, C5.1, C6.1, C7.1, L1.1[1_1], Q7.3[D_3], R14.1, R5.1, TP3.1[1_1], U6.1[VIN_1], U6.3[EN_3], U7.5[IN_5]

## VBUS  (9 pins)
C1.1, C2.1, D2.1[A1_1], J1.A4[VBUS_A4], J1.A9[VBUS_A9], J1.B4[VBUS_B4], J1.B9[VBUS_B9], R4.1, U8.4[V_{DD}_4]

## VCC_DW  (3 pins)
C3.1, R6.2, U9.5[VCC_5]

## VDDA  (4 pins)
C26.1, C27.1, FB1.2, U1.13[VDDA_13]

## No-connect / unconnected pins (39)
J1.A6 [D+_A6]
J1.B6 [D+_B6]
J1.A7 [D-_A7]
J1.B7 [D-_B7]
J1.A8 [SBU1_A8]
J1.B8 [SBU2_B8]
J4.6 [Pin_6_6]
J4.7 [Pin_7_7]
J4.8 [Pin_8_8]
SW1.4 [A_4]
SW1.5 [B_5]
SW1.3 [C_3]
SW1.6 [C_6]
U1.44 [PA11_44]
U1.45 [PA12_45]
U1.50 [PA15_50]
U1.41 [PA8_41]
U1.28 [PB2_28]
U1.57 [PB5_57]
U1.62 [PB9_62]
U1.8 [PC0_8]
U1.9 [PC1_9]
U1.2 [PC13_2]
U1.10 [PC2_10]
U1.11 [PC3_11]
U1.24 [PC4_24]
U1.25 [PC5_25]
U1.37 [PC6_37]
U1.38 [PC7_38]
U1.5 [PH0_5]
U1.6 [PH1_6]
U502.9 [INT2_9]
U502.10 [RESV_10]
U502.11 [RESV_11]
U502.2 [RESV_2]
U502.3 [RESV_3]
U6.4 [NC_4]
U7.6 [NC_6]
U9.4 [TD_4]

