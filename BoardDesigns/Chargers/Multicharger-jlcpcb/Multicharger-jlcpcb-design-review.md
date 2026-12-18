---
type: review
status: current
summary: Design review and JLCPCB sourcing check (2026-12-09) of Multicharger-jlcpcb, the V5.1 charger boards in use, finding the design sound but U106, D102, D103 and U101 unavailable or poor, with the replacements made in Multicharger-jlcpcb-v6.
---

# Multicharger-jlcpcb — design review and JLCPCB sourcing check

Date: 2026-12-09. Reviewed with KiCad 10.0.2 against KiCad 6 source files
(schematic `20211123`, board `20211014`). Stock figures come from JLCPCB's own
assembly-library endpoint (`cart.jlcpcb.com … getComponentDetail`) on the review date.

## Outcome: designer decisions (2026-12-09)

The changes were made as a new project, **`../Multicharger-jlcpcb-v6/`** ("BitTag Charger V6.0"),
so that this directory stays the record of the V5.1 boards in use. Layout is unchanged.

| Ref | V5.1 (this board) | V6.0 | Why |
|-----|-------------------|------|-----|
| U106 | AP7370-33SA-7 (C3745233) | **AP2210N-3.3TRG1 (C155508)** | Designer's choice over the XC6206 suggested below. Same SOT-23 pinout, keeps reverse-current protection, ±1% at 25 °C, 13.2 V VIN max, active (`TRG1`, not the NRND `TRE1`). 40.7k in stock. |
| C107 | 2.2 µF CL05A225MQ5NSNC | **4.7 µF CL05A475MP5NRNC (C23733, basic)** | AP2210 output stability. Its minimum stable ESR rises steeply at mA loads as COUT shrinks (datasheet p. 22), and a 6.3 V 0402 2.2 µF part derates to ~1 µF at 3.3 V. |
| U101 | TPS3700QDDCRQ1 | **TPS3700DDCR (C33002)** | As recommended |
| D102 | 19-217/BHC-ZL1M2RY/3T | **…/6T (C2986058)** | As recommended. MPN field corrected. |
| D103 | 19-217/GHC-YR1S2/3T | **…/6T (C2986059)** | As recommended |
| SW101 | CTS 219-4LPSTRF | unchanged | 807 in stock is enough |

**Charge-voltage constraint found after this review was first written.** The silkscreen
names the cells as Seiko MS920/MS621/MS518/MS414. Seiko specifies a 2.8–3.3 V charge
voltage with 3.1 V recommended, and says the source must not exceed 3.3 V. That rules
out the XC6206 below: at ±2% it can reach 3.366 V. The AP2210 at 25 °C (±1%,
3.267–3.333 V) matches the AP7370. JLC stocks no 3.1 V XC6206.

**Correction.** An earlier draft said the board "originally used the XC6206". That is
not established. The July 2023 KiCad CSV export lists the XC6206, while the JLCPCB
production BOM lists the AP7370. Which one was built is unknown.

## Verdict (as first written; see Outcome above for what was done)

**The design is electrically sound. One part blocks a JLCPCB order today, and two
more should be changed.** None of the changes needs a layout edit: each replacement
uses the same footprint and pinout.

| # | Ref | Current part | Problem | Replacement | Footprint change? |
|---|-----|--------------|---------|-------------|-------------------|
| 1 | U106 | AP7370-33SA-7 (C3745233) | **0 stock, and the datasheet is marked NOT RECOMMENDED FOR NEW DESIGN** | **XC6206P332MR-G (C5446)**, JLC *basic*, 740k in stock | No. SOT-23, same pinout (1 GND, 2 VOUT, 3 VIN). Re-check rotation (see below). |
| 2 | D102 | Everlight 19-217/BHC-ZL1M2RY/3T (C72041) | Discontinued, 0 stock | **19-217/BHC-ZL1M2RY/6T (C2986058)**, 1.6M in stock | No. Same die and bin; only the reel code changes. |
| 3 | D103 | Everlight 19-217/GHC-YR1S2/3T (C72043) | Discontinued, 0 stock | **19-217/GHC-YR1S2/6T (C2986059)**, 224k in stock | No. Same die and bin; only the reel code changes. |
| 4 | U101 | TPS3700QDDCRQ1 (C3658987) | 77 in stock, $2.57 | **TPS3700DDCR (C33002)**, 11.8k in stock, $1.42 | No. Same part in commercial grade, same DDC package. |

Kept as is, by decision: **SW101** CTS 219-4LPSTRF (807 in stock, one per board).
The designer confirmed 807 is enough.

## JLCPCB availability, every assembled part

| Ref | LCSC | MPN | JLC library | JLC stock | Status |
|-----|------|-----|-------------|-----------|--------|
| C101 | C1525 | CL05B104KO5NNNC | basic | 38.8M | OK |
| C106 | C52923 | CL05A105KA5NQNC | basic | 8.5M | OK. LCSC retail shows 0, but JLC assembly stock is separate. |
| C107 | C12530 | CL05A225MQ5NSNC | basic | 3.2M | OK |
| D101 | C2286 | KT-0603R | basic | 9.9M | OK |
| D102 | C72041 | 19-217/BHC-ZL1M2RY/3T | extended | **0** | **Replace (#2)** |
| D103 | C72043 | 19-217/GHC-YR1S2/3T | extended | **0** | **Replace (#3)** |
| D104 | C191023 | 1N5819WS | basic | 4.9M | OK |
| J104 | C2681563 | MINI 5PTP | extended | 52.6k | OK |
| R1 | C23228 | 0603WAF6800T5E | basic | 1.3M | OK |
| R101 | C23138 | 0603WAF3300T5E | basic | 2.4M | OK |
| R102, R105 | C22962 | 0603WAF2200T5E | basic | 3.3M | OK |
| R103 | C23265 | 0603WAF9102T5E | extended | 193k | OK (extended fee) |
| R104 | C22797 | 0603WAF1302T5E | basic | 535k | OK |
| R106 | C22843 | 0603WAF1501T5E | basic | 2.4M | OK |
| R107 | C4190 | 0603WAF2201T5E | basic | 4.7M | OK |
| SW101 | C3034155 | CTS 219-4LPSTRF | extended | 807 | Low, accepted |
| U101 | C3658987 | TPS3700QDDCRQ1 | extended | **77** | **Replace (#4)** |
| U106 | C3745233 | AP7370-33SA-7 | extended | **0** | **Replace (#1)** |

After the changes the extended-part count stays at 6: D102, D103, J104, R103, SW101
and U101. U106 moves from extended to basic.

## Notes on the replacements

### U106: XC6206P332MR-G loses the AP7370's reverse-current protection

The AP7370 datasheet lists *reverse current protection*, and that is a real
property in this circuit. With USB unplugged, a tag seated, and a DIP position closed,
the tag battery is connected to the LDO output:

TAG_VBAT → R1/R106/R107 → +3V3 → LDO output → VIN

The XC6206 datasheet does not claim reverse-current blocking. A PMOS LDO without it
conducts from output to input through the pass device's body diode. VIN would then
sit around 2.3–2.5 V and power U101, which sees TAG_VBAT below threshold, pulls
OUTA low and lights the red LED dimly. The tag would drain at roughly a few hundred µA
to ~1 mA, limited by the charge resistor. The R103/R104 divider also draws about
31 µA from the tag whenever it is seated, regardless of LDO type.

(Superseded: V6.0 uses the AP2210N-3.3, which has reverse-current protection.) The simple workaround is to not leave
tags on an unpowered charger. If that is not acceptable, the alternative is a
reverse-blocking LDO. I found none in SOT-23-3 with this pinout and good JLC stock;
TPS7A0533PDBZR (C2877921) matches the pinout but has no reverse protection either,
and its accuracy is 3%.

Other XC6206 limits: VIN max is 6 V, against about 4.7 V here after D104 (the AP7370
allowed 18 V). Accuracy is ±2% (the AP7370 is ±1%), which costs margin on the
green-LED threshold (below).

### U101: TPS3700DDCR

Same die, thresholds and package as the -Q1 part, without AEC-Q100 qualification,
which a bench charger does not need. Pinout checked against the TI datasheet
(DDC: 1 OUTA, 2 GND, 3 INA+, 4 INB−, 5 VDD, 6 OUTB). It matches the schematic.

### D102 / D103: Everlight /6T

`/3T` and `/6T` differ only in reel quantity. Electrical bin, package and polarity
mark are identical, so the CPL rotation should not change.

### JLC rotation check

- **U106** has `JlcRotOffset = 180` in the schematic, tuned to the AP7370's JLC
  library model. Different parts can sit in different orientations in JLC's library.
  Check pin 1 in JLC's placement preview after the swap.
- **J104** uses the same connector (C2681563) as `tagbase-lipo-v1`, whose J104
  rotation had to be fixed by hand on its JLCPCB order. Expect the same here.

## Design review

### Circuit summary

USB Mini-B VBUS → D104 Schottky (1N5819WS) → VIN → U106 3.3 V LDO → +3V3.
+3V3 drives the tag's VIN pogo (J103 pin 5) directly, and charges TAG_VBAT
(J103 pin 6) through DIP-selected resistors. The 680 Ω, 1.5 kΩ and 2.2 kΩ positions
can be combined, down to 385 Ω with all three closed (worst-case short-circuit
current 8.6 mA). The fourth position (R2) is not populated. U101 is a TPS3700 window
comparator watching TAG_VBAT through R103/R104 (91k/13k, ratio 8.0):

- **Red "No Go" (D101)**: OUTA is low when TAG_VBAT < 3.156 V nominal (VIT− 394.5 mV × 8).
- **Green "Go" (D103)**: OUTB is low when TAG_VBAT > 3.200 V nominal (VIT+ 400 mV × 8).
- **Blue (D102)**: VBUS present, about 9 mA through R102 (220 Ω).

Output polarity was confirmed against TI's pin-function table: OUTA asserts on
INA+ falling, OUTB asserts on INB− rising. The LED logic is correct.

The J103 pinout (2 GND, 5 TAG_3V3, 6 TAG_VBAT, 1/3/4 unconnected) matches the house
base convention used on `tagbase-jlcpcb-v7` and `TagPwrMonitor`.

### Finding: the green LED threshold has thin margin, especially with the 2.2 kΩ position

The divider's ~31 µA flows through the selected charge resistor, so a fully charged
cell settles below +3V3:

| Selected R | Divider-current drop | Final TAG_VBAT (nominal 3.30 V) |
|-----------|----------------------|---------------------------------|
| 385 Ω (all) | 12 mV | 3.288 V |
| 680 Ω | 21 mV | 3.279 V |
| 1.5 kΩ | 46 mV | 3.254 V |
| 2.2 kΩ | 68 mV | 3.232 V |

The green threshold spans 3.113–3.289 V once the TPS3700's ±1% VIT+ and the 1%
divider resistors are stacked. Nominally the 2.2 kΩ position clears it by 32 mV.
In the worst case it does not. With the XC6206 at −2% (3.234 V), the cell settles at
about 3.17 V, and **a unit with a high threshold may never show green on the 2.2 kΩ
setting**. Any load the tag places on its own VBAT lowers this further.

Not a blocker; accepted for V6.0. Two optional fixes:

- Scale the divider up 10× (910 kΩ / 130 kΩ). This makes the drop negligible and
  cuts battery drain on an unpowered charger to ~3 µA. The TPS3700's ±25 nA input
  current then adds up to ~0.7% threshold error, which is acceptable.
- Lower the threshold slightly, for example R103 = 88.7 kΩ (ratio 7.82, 3.13 V).

Resolved: the cells are Seiko MS series, rated 2.8–3.3 V with 3.1 V recommended.
3.3 V is at the top of that range, so lowering the source voltage would mean a
3.0 V regulator plus a lower threshold. That option was not taken for V6.0.

### Cleanup items (not blockers)

- **D102's `MPN` field says `19-217/GHC-YR1S2/3T` (the green part)** while its LCSC
  field is the blue part. Assembly uses LCSC, so the build is right, but the field
  misleads human review. Fix it while updating the LEDs.
- **U106's symbol is `XC6206PxxxMR` with Value `AP7370`.** After the swap, Value and
  symbol agree again.
- **The TPS3700 symbol exists only in the schematic's embedded cache.** `sym-lib-table`
  points to `kicad_libraries/lib_sch/Multicharger-jlcpcb.lib`, which does not exist,
  and the project's `Multicharger.kicad_sym` is empty. KiCad 10 warns, but the embedded
  copy works. Export it into a real library before editing the symbol.
- `Mounting_Holes` footprint library (MK101–104) is not in the lib table, and 23
  footprints differ from current stock library copies. These are library-drift
  warnings from the KiCad 6→10 jump. They do not affect the board.
- `Multicharger-jlcpcb.csv` and `.xml` are a stale July 2023 export (they still list
  XC6206 and R101 = 220 Ω). `production/bom.csv` is the current one. Consider deleting
  the stale pair to avoid confusion.
- The `.kicad_pro` has an uncommitted diff. KiCad 10 normalized it on open; the change
  is harmless. Saving the schematic or board in KiCad 10 upgrades the files permanently,
  and KiCad 6 can no longer open them.

### Verification basis

| Check | Result |
|-------|--------|
| KiCad 10 DRC (in place, project rules) | 0 clearance, 0 unconnected. 27 warnings, all library drift. |
| KiCad 10 ERC | 0 electrical. 9 warnings, all library links. |
| Schematic pin ↔ PCB pad nets (`padnet_crosscheck.py`) | 27 footprints, 0 mismatches |
| `production/gerber.zip` vs current board | 129/129 track-segment start points found in the Gerbers; all 9 layers and PTH/NPTH drill files present |
| Analyzer `rules_source` | `Multicharger-jlcpcb.kicad_pro` (correct) |
| U101 pinout and output polarity | TI TPS3700 datasheet, Pin Functions table and electrical characteristics |
| U106 pinout, accuracy and NRND status | Diodes AP7370 datasheet (SOT23 column; "NOT RECOMMENDED FOR NEW DESIGN") |
| TPS7A0533PDBZR pinout | TI TPS7A05 datasheet, DBZ column |

### Analyzer findings triaged as not applicable

- **EMC IO-001 / UC-001 / UC-002** (no filtering or ESD on J101–J104): this is a
  USB-powered bench charger. USB D+/D− are unconnected, J101/J102 are not populated,
  and J103 is a pogo array. Not relevant.
- **GP-004** low ground fill and **RP-001** missing stitching vias: these are DC nets
  at a few mA. Not relevant.
- **FD-001** no fiducials: JLCPCB places single boards without them. **TE-001** test
  points: not needed.

### Not performed

- **SPICE**: no simulator is installed. The threshold arithmetic above was done by hand.
- **XC6206 datasheet**: the Torex URL returned HTML, not a PDF. The pinout is taken
  from the KiCad stock `XC6206PxxxMR` symbol and the board's earlier use of the part.
  The reverse-current behaviour is inferred from the datasheet making no claim of
  protection.
- **Thermal analysis**: ran, with no findings. The LDO dissipates under 15 mW.
- **Prior review delta**: there is no prior review of this board.
- **J104 land pattern vs MINI 5PTP**: not re-derived. The same LCSC part on the same
  footprint family is used on `tagbase-lipo-v1`.
