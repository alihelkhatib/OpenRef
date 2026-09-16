# Ship-Path Coupon Controlled Schematic

**Document ID:** OR-HW-020-SCH  
**Revision:** 0.1  
**Input range:** 3.0 V to 4.2 V nominal; current-limited bench source  
**Status:** Provisional until PW-05 passes

## Power path and controls

| Ref | Exact device | Pin connections |
|---|---|---|
| J1 | `691137710002` | 1 `VBAT_SRC`; 2 `GND` |
| J2 | `M20-9990245` plus `M7566-05` shunt | 1 `VBAT_SRC`; 2 `VBAT`. Remove shunt and insert an ammeter/SMU between 1 and 2 for ship-current measurement. No alternate copper path is permitted. |
| Q1 | `DMP2035U-7` | 1 G=`GND` through R1; 2 S=`V_SHIP_IN`; 3 D=`VBAT`. This drain-at-pack orientation gives reverse-battery blocking. |
| U1 | `LTC2955ITS8-1#TRMPBF` | 1 ON=`GND`; 2 KILL=`KILL`; 3 TMR=`TMR`; 4 GND; 5 PB=`PB_FILT`; 6 VIN=`V_SHIP_IN`; 7 EN=`V_SHIP_ON_CTRL`; 8 INT=`INT_N` |
| U2 | `TPS22919DCKR` | 1 IN=`V_SHIP_IN`; 2 GND; 3 ON=`V_SHIP_ON_CTRL`; 4 NC; 5 QOD through R7 to `V_SHIP_OUT`; 6 VOUT=`V_SHIP_OUT` |
| U3 | `TPS259470LRPWR` | 1 EN/UVLO=`UVLO`; 2 OVLO=`OVLO`; 3 AUXOFF=`AUXOFF_N`; 4 FLT=`FLT_N`; 5 IN=`V_SHIP_OUT`; 6 OUT=`VSYS`; 7 dVdt=`DVDT`; 8 GND; 9 ILM=`ILM`; 10 ITIMER=`ITIMER` |
| Q2 | `2N7002K-7` | 1 G=`KILL_GATE`; 2 S=`GND`; 3 D=`KILL`; open-drain simulated MCU shutdown |
| SW1 | `KSC222JLFS` | momentary connection `PB_RAW` to `GND` for wake and long-press forced shutdown |
| SW2 | `KSC222JLFS` | momentary connection `V_SHIP_OUT` to `KILL_GATE` for simulated MCU/open-drain shutdown |
| J3 | `M20-9990345` | 1 `V_SHIP_OUT`; 2 `KILL_GATE`; 3 `GND`. Shunt 1-2 commands KILL low; shunt 2-3 forces Q2 off for hung-firmware simulation. |
| J4 | `691137710002` | 1 `VSYS`; 2 `GND`; external electronic/dummy load |
| J5 | `M20-9990245` | shunts R18 10 kohm load onto `VSYS` |
| J6 | `M20-9990245` | shunts R19 100 ohm/0.75 W load onto `VSYS` |
| J7 | `M20-9990245` | shunts C12 100 uF onto `VSYS` for startup/inrush tests |

## Supporting network

| Ref | Value / exact MPN | From | To | Purpose |
|---|---|---|---|---|
| R1 | 100 kohm `RC0603FR-07100KL` | Q1.G | GND | reverse-stage gate bias |
| R2 | 1 kohm `RC0603FR-071KL` | PB_RAW | PB_FILT | button/noise filter |
| C1 | 10 nF `GRM188R71H103KA01D` | PB_FILT | GND | button/noise filter |
| C2 | 0.68 uF `GRM188R71A684KA61D` | TMR | GND | nominal 3.58 s forced-off timer |
| C3 | 0.1 uF `GRM188R71C104KA01D` | V_SHIP_IN | GND | U1 local bypass |
| R3 | 100 kohm `RC0603FR-07100KL` | V_SHIP_OUT | KILL | automatic hardware hold; no MCU needed |
| R4 | 100 kohm `RC0603FR-07100KL` | V_SHIP_OUT | INT_N | LTC2955 open-drain INT pull-up |
| R5 | 100 kohm `RC0603FR-07100KL` | V_SHIP_OUT | KILL_GATE | SW2 gate drive limit |
| R6 | 1 Mohm `RC0603FR-071ML` | KILL_GATE | GND | Q2 default off |
| C4 | 1 uF `GRM188R71A105KA61D` | V_SHIP_IN | GND | U2 input bypass |
| C5 | 1 uF `GRM188R71A105KA61D` | V_SHIP_OUT | GND | U2 output bypass |
| R7 | 1 kohm `RC0603FR-071KL` | U2.QOD | V_SHIP_OUT | controlled output discharge |
| C6 | 1 uF `GRM188R71A105KA61D` | V_SHIP_OUT | GND | U3 local input bypass |
| R8 | 160 kohm `RC0603FR-07160KL` | V_SHIP_OUT | UVLO | UVLO upper divider |
| R9 | 120 kohm `RC0603FR-07120KL` | UVLO | GND | nominal 2.80 V turn-on threshold |
| R10 | 332 kohm `RC0603FR-07332KL` | V_SHIP_OUT | OVLO | OVLO upper divider |
| R11 | 110 kohm `RC0603FR-07110KL` | OVLO | GND | nominal 4.82 V overvoltage threshold |
| C7 | 3.3 nF `GRM188R71H332KA01D` | DVDT | GND | nominal 0.61 V/ms output slew |
| R12 | 4.42 kohm `RC0603FR-074K42L` | ILM | GND | nominal 0.75 A active current limit |
| C8 | 10 nF `GRM188R71H103KA01D` | ITIMER | GND | current-limit fault timer |
| R13 | 100 kohm `RC0603FR-07100KL` | VSYS | FLT_N | fault pull-up |
| R14 | 100 kohm `RC0603FR-07100KL` | VSYS | AUXOFF_N | AUXOFF pull-up |
| C9 | 10 uF `GRM21BR61A106KE19L` | VSYS | GND | U3 output capacitor |
| R18 | 10 kohm `RC1206FR-0710KL` | J5.2 | GND | optional light load |
| R19 | 100 ohm `CRCW1206100RFKEAHP` | J6.2 | GND | optional 30-42 mA load |
| C12 | 100 uF `EEE-FK1A101P` | J7.2 | GND | optional startup load capacitor |

J5/J6/J7 pin 1 is `VSYS`. Fit a shunt only for the desired load. Do not fit
J5-J7 shunts during ship-current measurements.

## Required test points

`TP_VBAT_SRC`, `TP_VBAT`, `TP_V_SHIP_IN`, `TP_V_SHIP_OUT`, `TP_VSYS`,
`TP_V_SHIP_ON_CTRL`, `TP_KILL`, `TP_PB`, `TP_INT`, `TP_TMR`, `TP_UVLO`,
`TP_OVLO`, `TP_DVDT`, `TP_ILM`, `TP_ITIMER`, `TP_FLT`, `TP_AUXOFF`, and two
`TP_GND` points are 2.0 mm plated probe pads. `V_SHIP_ON_CTRL` is the control
signal requested as V SHIP ON; `V_SHIP_OUT` is the switched power rail. Keeping
these names distinct prevents the earlier Rev-A documentation ambiguity.

## Design calculations and limits

- LTC2955 timer: `t = C_TMR / 0.19 uF/s = 0.68 / 0.19 = 3.58 s` nominal.
- TPS259470 UVLO: `1.20 * (1 + 160/120) = 2.80 V` nominal. The 3.0 V test
  point is deliberately close enough to expose tolerance and brownout behavior.
- TPS259470 OVLO: `1.20 * (1 + 332/110) = 4.82 V` nominal.
- TPS259470 current limit: `3334 / 4420 = 0.754 A` nominal.
- TPS259470 slew: `2000 / 3300 = 0.606 V/ms` nominal.

Component tolerances, threshold distributions, switch leakage, Q1 leakage,
PCB contamination, capacitor bias dependence, exact forced-off delay, and the
3.0 V startup/brownout margin cannot be qualified from calculations. PW-05
measures them on three independently assembled coupons.
