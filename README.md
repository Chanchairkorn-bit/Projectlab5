# Projectlab5 — FET Analyzer (Lab 05 + Lab 06)

**ENG29 2121 Computer Programming for Electrical Engineers — Individual Project**
ผู้จัดทำ: นาย ชาญไชยกรณ์ คานกลาง

Repo เดียวต่อยอดจาก Lab 05:

| แลป | สิ่งที่ได้ | วิธีเปิด |
|---|---|---|
| **Lab 05** | N-channel JFET Transfer Characteristic + Self-Bias Q-point (CLI + เว็บเสริม) | `py run.py selftest` · `py run.py web --port 8000` |
| **Lab 06** | **FET Bias & Q-Point Analyzer Web UI** — JFET · d-MOSFET · e-MOSFET × fixed / self / divider / feedback, EE01–EE09 | `py run.py fetweb --port 8001` → <http://127.0.0.1:8001/> |

---

# Lab 06 — FET Bias & Q-Point Analyzer (Web UI)

เว็บแอปพลิเคชัน (Python standard library ล้วน — `http.server` + HTML/CSS + inline SVG + matplotlib PNG, ไม่มี Flask/JS framework)
สำหรับวิเคราะห์ DC operating point ของ **N-channel FET 3 ตระกูล × วิธีไบแอส** ครบ 9 เคส EE01–EE09
พร้อมกราฟวิศวกรรม 2 แผง, node voltages, การตรวจย่านการทำงาน, การเลือกรากทางกายภาพ, คำเตือน และ parameter sweep

![Lab 06 Web UI — EE02](docs/screenshots/web_ee02_self_jfet.jpeg)

## เริ่มใช้งาน Lab 06

```powershell
py -m pip install -r requirements.txt    # matplotlib >= 3.8 (dependency เดียว)
py run.py fetweb --port 8001             # เปิด http://127.0.0.1:8001/
```

- **หน้าเริ่มต้น = EE02** (JFET self-bias: I<sub>DQ</sub> = 2 mA, V<sub>GSQ</sub> = −2 V, V<sub>DSQ</sub> = 9 V, SATURATION)
- ปุ่ม **EE01–EE09** ด้านบน = เรียกเคสตามใบงานทันที
- เปลี่ยน **FET family / Bias method** → ฟอร์มเปลี่ยนช่องให้อัตโนมัติ (fixed/feedback ไม่มี R<sub>S</sub> เพราะ source ลงกราวด์)
- แก้ค่าใดก็ได้ (VDD, RD, RS, R1, R2, RG, VGG, IDSS, VP, VT, K — ทุกช่องมีหน่วยแยก) แล้วกด **Analyze Q-point**
- ส่วน **6 · Parameter study** เลือกพารามิเตอร์แล้วกด **Re-analyze ±20 %** → ตาราง + กราฟ Q-point ที่ขยับจริง

## สิ่งที่ Lab 06 ทำได้

| # | ความสามารถ |
|---|---|
| 1 | 3 ตระกูล: JFET, d-MOSFET (V<sub>GS</sub> บวกได้), e-MOSFET (V<sub>T</sub>, K) |
| 2 | 4 วิธีไบแอส: Fixed, Self, Voltage divider, Drain-to-gate feedback — ครบ 9 เคส EE01–EE09 |
| 3 | สมการอุปกรณ์: Shockley I<sub>D</sub> = I<sub>DSS</sub>(1 − V<sub>GS</sub>/V<sub>P</sub>)² และ I<sub>D</sub> = K(V<sub>GS</sub> − V<sub>T</sub>)² |
| 4 | สมการไบแอสรวมรูปเส้นตรง V<sub>GS</sub> = A − B·I<sub>D</sub> แล้วแก้ด้วย bisection บน V<sub>GS</sub> ในช่วงที่โมเดลใช้ได้ (รากเดียว) |
| 5 | รายงาน I<sub>DQ</sub>, V<sub>GSQ</sub>, V<sub>DSQ</sub>, V<sub>G</sub>, V<sub>S</sub>, V<sub>D</sub>, V<sub>DS(sat,min)</sub> + residual + ขั้นตอนแทนค่า |
| 6 | ตารางรากสมการกำลังสอง: รากที่รับ (accepted) และรากที่ทิ้ง (rejected) พร้อมเหตุผล |
| 7 | สถานะ: `MODEL_VALID` / `REGION_FAIL` / `CUTOFF` / `INPUT_INVALID` / `NO_ROOT` — ไม่ยืนยัน Q-point เมื่อโมเดลไม่ครอบคลุม (ER-02) |
| 8 | กราฟ 2 แผง: (A) transfer characteristic × bias line, (B) DC drain load line + เส้นขอบ Saturation + แรเงา Ohmic (ไม่เอา Shockley ไปทับ load line) |
| 9 | Schematic SVG 12 แบบ แยกสัญลักษณ์ JFET / d-MOSFET / e-MOSFET และเปลี่ยนตามวิธีไบแอส |
| 10 | คำเตือน W1–W10 (ohmic, ใกล้ขอบ, ใกล้ cutoff, JFET forward bias, d-MOSFET V<sub>GS</sub> > 0.5 V, ไม่มีไบแอส, ฯลฯ) |
| 11 | Parameter sweep ±20 % (5 ค่า) พร้อมตารางและกราฟ; R<sub>G</sub> ไม่มีผล DC (I<sub>G</sub> = 0) |
| 12 | หน่วยกำกับทุกค่า + ระบุ "All voltages measured from ground (0 V)"; ตัวเลข กราฟ และสถานะมาจาก `QPoint` เดียวกัน (ER-03) |

## ผลการตรวจสอบ Lab 06

```powershell
py run.py ee                          # EE cases: 9/9 PASS | limit cases: 5/5 PASS
py -m unittest discover -s tests      # Ran 40 tests ... OK (Lab 05 15 + Lab 06 25)
```

| Case | ตระกูล × วิธี | I<sub>DQ</sub> (mA) | V<sub>GSQ</sub> (V) | V<sub>DSQ</sub> (V) | สถานะ |
|---|---|---|---|---|---|
| EE01 | JFET × Fixed | 2.0000 | −2.0000 | 11.0000 | PASS |
| EE02 | JFET × Self | 2.0000 | −2.0000 | 9.0000 | PASS |
| EE03 | JFET × Divider | 4.1270 | −1.1270 | 6.7460 | PASS |
| EE04 | d-MOSFET × Fixed (+V<sub>GS</sub>) | 12.5000 | +1.0000 | 8.7500 | PASS |
| EE05 | d-MOSFET × Self | 3.0557 | −1.5279 | 10.4164 | PASS |
| EE06 | d-MOSFET × Divider | 11.2660 | +0.7468 | 7.1138 | PASS |
| EE07 | e-MOSFET × Fixed | 4.0000 | +4.0000 | 7.0000 | PASS |
| EE08 | e-MOSFET × Divider | 2.0000 | +4.0000 | 10.0000 | PASS |
| EE09 | e-MOSFET × Feedback | 4.0000 | +4.0000 | 4.0000 | PASS |

Model-limit cases (ER-02): **X1** VDD 6 V → `OHMIC` + W3 · **X2** e-MOSFET V<sub>G</sub> < V<sub>T</sub> → `CUTOFF` · **X3** JFET V<sub>GG</sub> +2 V → `INPUT INVALID` + W7 · **X4** EE03 รากที่ถูกทิ้ง −8.873 V · **X5** V<sub>GG</sub> = 0, R<sub>S</sub> = 0 → W1

รายละเอียดทั้งหมด (คำนวณมือทุกเคส, root selection, sensitivity, ER mapping, ภาพหลักฐาน): [`docs/lab06-validation.md`](docs/lab06-validation.md)

## คำสั่ง CLI ของ Lab 06 (เพิ่มจาก Lab 05)

```powershell
py run.py fetweb --port 8001                          # Lab 06 Web UI
py run.py ee                                          # EE01–EE09 + X1–X5
py run.py fet --device jfet --bias self --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
py run.py fet --device dmos --bias fixed --vdd 15 --rd 0.5 --rs 0 --vgg 1 --idss 8 --vp -4
py run.py fet --device emos --bias feedback --vdd 12 --rd 2 --rs 0 --rg 1 --vt 2 --k 1
```

`fet` เขียน `outputs/lab06/<device>_<bias>.png` และ `.txt` (รายงาน + ขั้นตอน + warning + roots)

## แบบจำลอง Lab 06

```text
JFET / d-MOSFET   ID = IDSS (1 − VGS/VP)²      VP < 0 ;  JFET: VP ≤ VGS ≤ 0
e-MOSFET          ID = K (VGS − VT)²           VGS > VT ;  VGS ≤ VT → Cutoff (ID = 0)
Fixed             VGS = VGG                    (RS = 0, source grounded)
Self              VGS = −ID·RS                 (VG = 0)
Divider           VGS = VDD·R2/(R1 + R2) − ID·RS
Feedback          VGS = VD = VDD − ID·(RD + RS)   (IG = 0)
Node voltages     VS = ID·RS ,  VD = VDD − ID·RD ,  VDS = VDD − ID(RD + RS)
Saturation        VDS ≥ VGS − VP  (JFET/d-MOS)  หรือ  VDS ≥ VGS − VT  (e-MOS)
```

- V<sub>GS</sub> ≤ V<sub>P</sub> (หรือ ≤ V<sub>T</sub>) → **Cutoff** · V<sub>DS</sub> < V<sub>GS</sub> − V<sub>P</sub> → **Ohmic** (ไม่ใช้สมการกำลังสอง)
- JFET กับ V<sub>GS</sub> > 0 V → **Input invalid** (W7) · d-MOSFET V<sub>GS</sub> > 0.5 V → เตือน W8 (gate junction forward bias)
- R<sub>G</sub> ไม่มีผลต่อ DC เพราะ I<sub>G</sub> = 0

## ภาพหลักฐานหน้าเว็บ

| EE02 — JFET self-bias | EE03 — JFET divider |
|---|---|
| ![](docs/screenshots/web_ee02_self_jfet.jpeg) | ![](docs/screenshots/web_ee03_divider_jfet.jpeg) |
| **EE04 — d-MOSFET fixed (V<sub>GS</sub> > 0)** | **EE09 — e-MOSFET feedback** |
| ![](docs/screenshots/web_ee04_fixed_dmos.jpeg) | ![](docs/screenshots/web_ee09_feedback_emos.jpeg) |
| **X1 — Region fail (VDD 6 V)** | **X2 — Cutoff (e-MOSFET V<sub>G</sub> < V<sub>T</sub>)** |
| ![](docs/screenshots/web_ohmic_vdd6.jpeg) | ![](docs/screenshots/web_cutoff_emos.jpeg) |
| **X3 — Input invalid (JFET V<sub>GG</sub> = +2 V)** | **กราฟ 2 แผงจาก CLI (`outputs/lab06/ee02.png`)** |
| ![](docs/screenshots/web_invalid_jfet.jpeg) | ![](outputs/lab06/ee02.png) |

### ไฟล์ Word: หลักฐานผลลัพธ์ตามตารางคอมเมนต์ (EE01–EE09)

[`docs/Lab06_Evidence_Checklist.docx`](docs/Lab06_Evidence_Checklist.docx) — แคปผลจากเว็บแอปจริงรายข้อตามตารางคอมเมนต์ handout พร้อมระบุว่าแต่ละภาพคือข้อไหน (36 ภาพ, 34 หน้า)

| ข้อ | เคส | ภาพที่ | ผลที่เห็น |
|---|---|---|---|
| ข้อ 1 | EE02 JFET self-bias | 1.1–1.3 | Shockley ∩ bias line ที่ Q(−2 V, 2 mA); drain load line ผ่าน Q(9 V, 2 mA) |
| ข้อ 2 | EE03 JFET divider | 2.1–2.3 | V<sub>G</sub> = 3 V ≠ V<sub>GSQ</sub> = −1.127 V; root −8.873 V ถูก reject, −1.127 V accepted |
| ข้อ 3 | EE04 d-MOSFET fixed | 3.1–3.3 | V<sub>GSQ</sub> = +1 V ทำงานได้, I<sub>DQ</sub> = 12.5 mA, MODEL_VALID + W2, W8 |
| ข้อ 4 | EE06 d-MOSFET divider | 4.1–4.3 | V<sub>G</sub> = 3 V, V<sub>S</sub> = 2.2532 V → V<sub>GSQ</sub> = +0.7468 V; V<sub>DSQ</sub> = 7.1138 V → SATURATION (+W8) |
| ข้อ 5 | EE07 e-MOSFET fixed | 5.1–5.6 | ID = K(V<sub>GS</sub> − V<sub>T</sub>)² = 1 mA/V²·(4 − 2)² = 4 mA; ลด V<sub>G</sub> = 1.5 V < V<sub>T</sub> → CUTOFF, I<sub>DQ</sub> = 0 |
| ข้อ 6 | EE08 e-MOSFET divider | 6.1–6.3 | V<sub>G</sub> = 5 V, R<sub>S</sub> = 0.5 kΩ → V<sub>S</sub> = 1 V, V<sub>GSQ</sub> = 4 V, I<sub>DQ</sub> = 2 mA |
| ข้อ 7 | EE09 e-MOSFET feedback | 7.1–7.3 | V<sub>G</sub> = V<sub>D</sub> = V<sub>GSQ</sub> = V<sub>DSQ</sub> = 4 V, I<sub>DQ</sub> = 4 mA (square-law ∩ feedback line) |
| เพิ่มเติม | EE01 JFET fixed, EE05 d-MOSFET self | 8.1–8.3, 9.1–9.3 | เลือกค่าพร้อมเหตุผล: EE01 I<sub>DQ</sub> = 2 mA / V<sub>DSQ</sub> = 11 V; EE05 I<sub>DQ</sub> = 3.0557 mA / V<sub>GSQ</sub> = −1.5279 V |
| ภาคผนวก ก | X1 (VDD 6 V), X3 (JFET V<sub>GG</sub> +2 V) | ก.1–ก.6 | REGION_FAIL (OHMIC) + W3; INPUT_INVALID + W7 |

ภาพเต็มหน้าและภาพตัดเก็บที่ [`docs/evidence/lab06/`](docs/evidence/lab06/) (สร้างซ้ำได้ด้วย `build_evidence.py` + `build_docx.py` ในโฟลเดอร์เดียวกัน)

---

# Lab 05 — JFET Analyzer (CLI)

**ENG29 2121 Computer Programming for Electrical Engineers — Lab 05 (Individual Project)**

โปรแกรม Python (CLI) สำหรับวิเคราะห์ **N-channel JFET** แบบ DC:
คำนวณ **Transfer Characteristic** ตามสมการ Shockley และ **Q-point ของวงจร Self-Bias**
พร้อมตรวจย่านการทำงาน (Saturation / Ohmic / Cutoff), รายงาน residual และคำเตือนเมื่อแบบจำลองใช้ไม่ได้

> โปรเจกต์ใหม่แยกจาก BJT Simulator (Lab 02–04) ตามข้อกำหนดของใบงาน — ไม่มี Flask / ngspice / GUI

![Transfer characteristic](outputs/transfer_curve.png)

---

## คุณสมบัติ

| # | ความสามารถ |
|---|---|
| 1 | Transfer curve I<sub>D</sub> = I<sub>DSS</sub>(1 − V<sub>GS</sub>/V<sub>P</sub>)² ช่วง V<sub>P</sub> ≤ V<sub>GS</sub> ≤ 0 (201 จุด) |
| 2 | Self-Bias Solver ด้วยวิธี Bisection บนช่วง [0, I<sub>DSS</sub>] (รากเดียว ไม่ต้องเดา) |
| 3 | รองรับ Fixed Gate Bias ผ่าน V<sub>GG</sub> ด้วยสมการร่วม V<sub>GS</sub> = −V<sub>GG</sub> − I<sub>D</sub>R<sub>S</sub> |
| 4 | Q-point ครบ: V<sub>GSQ</sub>, I<sub>DQ</sub>, V<sub>DSQ</sub>, V<sub>D</sub>, V<sub>S</sub> พร้อมหน่วยทุกค่า |
| 5 | ตรวจย่าน: V<sub>DS</sub> ≥ V<sub>GS</sub> − V<sub>P</sub> หรือไม่ + คำเตือน W1–W6 |
| 6 | Residual r₁ (Shockley) และ r₂ (bias) ยืนยันความแม่นยำเชิงตัวเลข |
| 7 | กราฟ PNG (transfer curve + self-bias line + จุด Q) และตาราง CSV |
| 8 | หน่วยเข้า/ออกเลือกได้: A·mA·µA, V·mV, Ω·kΩ·MΩ (แปลงเป็น SI ก่อนคำนวณเสมอ) |
| 9 | คำสั่ง `selftest` รัน validation J1–J7 เทียบกับการคำนวณมือ |

---

## ติดตั้ง

```powershell
py -m pip install -r requirements.txt   # matplotlib >= 3.8
```

ต้องใช้ Python 3.10 ขึ้นไป (ทดสอบบน 3.14.2)

---

## วิธีใช้

### 1) เคสเริ่มต้นตามใบงาน (J4)

```powershell
py run.py
```

ค่าเริ่มต้น: I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V, V<sub>DD</sub> = 15 V, R<sub>D</sub> = 2 kΩ, R<sub>S</sub> = 1 kΩ, R<sub>G</sub> = 1 MΩ

```text
[2] Q-POINT (quiescent operating point)
  VGSQ = -2.000 V
  IDQ  = 2.000 mA
  VDSQ = 9.000 V
  VD   = 11.00 V
  VS   = 2.000 V
  VDS(sat,min) = VGSQ - VP = -2 V - (-4 V) = 2.000 V

[3] REGION STATUS
  Region: SATURATION
  Check : VDS = 9 V >= VDS(sat,min) = 2 V -> PASS
  Verdict: Shockley model APPLICABLE for this Q-point.
```

### 2) ตรวจ Transfer Curve ที่ V<sub>GS</sub> ที่ต้องการ (J1–J3)

```powershell
py run.py transfer --vgs -2          # ID = 2.000 mA
py run.py transfer --vgs 0           # ID = 8.000 mA = IDSS
py run.py transfer --vgs -4          # ID = 0 A (cutoff)
```

### 3) ไฟเลี้ยงต่ำ → ต้องได้คำเตือน (J5)

```powershell
py run.py bias --vdd 6
```

```text
  Region: OHMIC / TRIODE
  Check : VDS = 0 V < VDS(sat,min) = 2 V -> FAIL
  Verdict: Shockley model NOT APPLICABLE (ohmic/triode); do not trust IDQ.
  ! W3  VDS = 0 V < VDS(sat,min) = 2 V: the device is in the ohmic/triode region ...
```

### 4) วงจร Fixed Gate Bias (J7 — โจทย์จากภาพในห้องเรียน)

```powershell
py run.py bias --vdd 16 --rd 2 --rs 0 --vgg 2 --idss 10 --vp -8
```

```text
  IDQ  = 5.625 mA , VGSQ = -2 V , VDSQ = 4.750 V
  VDS(sat,min) = 6.000 V  ->  OHMIC + W2 (RS = 0) + W3
```

### 5) อินพุตผิดเงื่อนไข (J6)

```powershell
py run.py bias --vp 2               # ERROR: VP must be < 0 V ...  (exit 2)
py run.py transfer --vgs 1          # ERROR: VGS = 1 V is > 0 V ... (exit 2)
```

### 6) Validation ทั้งหมด

```powershell
py run.py selftest                  # 7/7 cases PASS (Lab 05)
py run.py ee                        # EE cases: 9/9 PASS | limit cases: 5/5 PASS (Lab 06)
py -m unittest discover -s tests    # 40 tests OK (Lab 05 15 + Lab 06 25)
```

### ตัวเลือกที่ใช้บ่อย

| ตัวเลือก | ความหมาย | ค่าเริ่มต้น |
|---|---|---|
| `--idss 8 --idss-unit ma` | I<sub>DSS</sub> + หน่วย (a / ma / ua) | 8 mA |
| `--vp -4 --vp-unit v` | V<sub>P</sub> + หน่วย (v / mv), ต้อง < 0 | −4 V |
| `--vdd 15 --vdd-unit v` | ไฟเลี้ยง V<sub>DD</sub> | 15 V |
| `--rd 2 --rd-unit kohm` | R<sub>D</sub> (ohm / kohm / mohm) | 2 kΩ |
| `--rs 1 --rs-unit kohm` | R<sub>S</sub> (0 = Fixed Gate Bias) | 1 kΩ |
| `--rg 1 --rg-unit mohm` | R<sub>G</sub> (ไม่มีผลต่อ Q-point) | 1 MΩ |
| `--vgg 0 --vgg-unit v` | แบตเตอรี่ไบแอสเกต | 0 V |
| `--unit-current a` / `--unit-voltage mv` | หน่วยที่ใช้แสดงผล | mA / V |
| `--points 201` | จำนวนจุดของ transfer table | 201 |
| `--outdir outputs` | โฟลเดอร์ผลลัพธ์ | `outputs/` |
| `--no-plot` / `--no-csv` | ไม่ต้องสร้างกราฟ / CSV | – |

> ⚠️ `mohm` ในที่นี้คือ **MΩ (mega-ohm)** ไม่ใช่ milli-ohm — ตัวต้านทาน 2 Ω ให้ใช้ `--rd 2 --rd-unit ohm`

---

## เว็บ UI (ไม่บังคับ)

Lab 05 ไม่ได้บังคับให้ทำเว็บ — CLI คือสิ่งที่ใช้ให้คะแนน แต่มีหน้าเว็บให้ดูผลแบบกราฟิกได้โดย
**ไม่เพิ่ม dependency** (ใช้ `http.server` ของ Python มาตรฐาน)

```powershell
py run.py web --port 8000
```

แล้วเปิด <http://127.0.0.1:8000/> — กรอกค่าพารามิเตอร์แล้วกด **Analyze Q-point**
จะเห็นกราฟ, Q-point, สถานะย่าน, residual และคำเตือน W1–W6 ในหน้าเดียว
(ปุ่มดาวน์โหลด CSV อยู่ในหน้าเดียวกัน)

> ช่อง **VGG** คือแรงดันแบตเตอรี่ไบแอสเกต (ค่าบวก เช่น `2`; `0` = self-bias)
> ค่า V<sub>GS</sub> จริงถูกคำนวณจาก V<sub>GS</sub> = −V<sub>GG</sub> − I<sub>D</sub>R<sub>S</sub> และแสดงในผลลัพธ์

> หน้าเว็บเรียกใช้ `solve()` / `save_transfer_plot()` ชุดเดียวกับ CLI ผลจึงตรงกันเสมอ
> และไม่ต้องติดตั้ง Flask

---

## โครงสร้างโปรเจกต์

```text
Projectlab5/
├── run.py                  # entry point: py run.py ...
├── requirements.txt        # matplotlib>=3.8
├── src/
│   ├── cli.py              # argparse, unit flags, เขียนไฟล์, exit code (Lab 05 + fet / ee / fetweb)
│   ├── units.py            # แปลงหน่วย → SI, format ตัวเลข (+ GAIN_UNITS สำหรับ K)
│   ├── jfet_model.py       # (Lab 05) Shockley transfer model + ตรวจขอบเขต VGS
│   ├── bias.py             # (Lab 05) Bisection solver, Q-point, region, residual, warnings
│   ├── report.py           # (Lab 05) รายงานข้อความ + CSV
│   ├── plot.py             # (Lab 05) กราฟ PNG (matplotlib Agg, headless)
│   ├── web.py              # (Lab 05) หน้าเว็บ local ด้วย http.server (port 8000)
│   ├── cases.py            # (Lab 05) validation J1–J7 (expected จากมือ)
│   ├── fet_device.py       # (Lab 06) 3 ตระกูล FET: JFET / d-MOSFET / e-MOSFET + gate window
│   ├── fetbias.py          # (Lab 06) VGS = A − B·ID solver, status, roots, warnings W1–W10, sweep
│   ├── ee_cases.py         # (Lab 06) EE01–EE09 + model-limit X1–X5
│   ├── fetplot.py          # (Lab 06) กราฟ 2 แผง (transfer × bias line, load line) + sweep plot
│   ├── schematic.py        # (Lab 06) schematic SVG 12 แบบ (device × method)
│   ├── fetreport.py        # (Lab 06) รายงานข้อความ CLI
│   └── fetweb.py           # (Lab 06) Web UI (port 8001)
├── tests/
│   ├── test_jfet.py        # unittest 15 เคส (Lab 05)
│   └── test_fet.py         # unittest 25 เคส (Lab 06: EE01–EE09, limits, sweep, web logic)
├── docs/
│   ├── ideas.md            # Before AI + AI Review R1–R14 + การตัดสินใจ (Lab 05)
│   ├── design.md           # FR/NFR/Acceptance/IO contract/architecture (Lab 05 + §12 Lab 06)
│   ├── validation.md       # J1–J7 + การคำนวณมือ + ผลรันจริง (Lab 05)
│   ├── lab06-validation.md # EE01–EE09 + X1–X5 + คำนวณมือ + sensitivity + ER mapping (Lab 06)
│   ├── Lab06_Evidence_Checklist.docx # หลักฐานแคปผลรายข้อตามคอมเมนต์ handout (EE01–EE09, 34 หน้า)
│   ├── evidence/lab06/     # ภาพเต็มหน้า + ภาพตัด A/B/C + build_evidence.py + build_docx.py
│   ├── screenshots/        # ภาพหน้าเว็บ Lab 06 (EE02, EE03, EE04, EE09, X1, X2)
│   └── submission.md       # checklist ส่งงาน + URL/SHA
├── outputs/
│   ├── ...                 # (Lab 05) report.txt, transfer_curve.csv, transfer_curve.png
│   └── lab06/              # (Lab 06) ee01–ee09.png, x1–x5.png, sweep_ee02_rs.png
└── run.py
```

---

## แบบจำลองและข้อจำกัด

```text
Shockley    ID = IDSS (1 − VGS/VP)²        (VP < 0, VP ≤ VGS ≤ 0)
Bias        VGS = −VGG − ID·RS             (VGG = 0 → Self-Bias)
            VD = VDD − ID·RD , VDS = VDD − ID(RD + RS)
Saturation  VDS ≥ VGS − VP
```

- V<sub>GS</sub> ≤ V<sub>P</sub> → **Cutoff** (I<sub>D</sub> = 0) · V<sub>GS</sub> > 0 → **นอกขอบเขต** (โปรแกรมปฏิเสธ)
- V<sub>DS</sub> < V<sub>GS</sub> − V<sub>P</sub> → **Ohmic/Triode** → โปรแกรมเตือน `W3` และไม่รับรอง I<sub>DQ</sub>
- ไม่รวม channel-length modulation (λ), I<sub>GSS</sub>, breakdown, C<sub>iss</sub>/C<sub>rss</sub>, อุณหภูมิ
- I<sub>DSS</sub> และ V<sub>P</sub> กระจายกว้างระหว่างอุปกรณ์จริง — ผลที่ได้เป็นค่าประมาณจากพารามิเตอร์ที่กรอก

รายละเอียดทั้งหมดอยู่ใน [`docs/design.md`](docs/design.md)

---

## ผลการตรวจสอบ

| Case | สาระ | ผล |
|---|---|---|
| J1 | V<sub>GS</sub> = 0 → I<sub>D</sub> = I<sub>DSS</sub> = 8 mA | ✅ PASS |
| J2 | V<sub>GS</sub> = V<sub>P</sub> → I<sub>D</sub> = 0 (Cutoff) | ✅ PASS |
| J3 | V<sub>GS</sub> = −2 V → I<sub>D</sub> = 2 mA | ✅ PASS |
| J4 | Self-bias: I<sub>DQ</sub> = 2 mA, V<sub>DSQ</sub> = 9 V, Saturation | ✅ PASS |
| J5 | V<sub>DD</sub> = 6 V → V<sub>DS</sub> = 0 V < 2 V → Ohmic + W3 | ✅ PASS |
| J6 | V<sub>P</sub> ≥ 0 / V<sub>GS</sub> > 0 → ปฏิเสธพร้อมข้อความ | ✅ PASS |
| J7 | Fixed gate bias: I<sub>DQ</sub> = 5.625 mA แต่ V<sub>DS</sub> = 4.75 V < 6 V → Ohmic | ✅ PASS |

รายละเอียดพร้อมการคำนวณมือ: [`docs/validation.md`](docs/validation.md)

---

## เอกสาร

- [`docs/ideas.md`](docs/ideas.md) — ไอเดียก่อนใช้ AI, AI Review R1–R14, การตัดสินใจของนักศึกษา
- [`docs/design.md`](docs/design.md) — Problem, FR/NFR, Acceptance Criteria, I/O Contract, Architecture
- [`docs/validation.md`](docs/validation.md) — J1–J7 (Input → Expected → Observed → PASS/FAIL) (Lab 05)
- [`docs/lab06-validation.md`](docs/lab06-validation.md) — EE01–EE09, X1–X5, คำนวณมือ, sensitivity, ER-01–ER-06 (Lab 06)
- [`docs/submission.md`](docs/submission.md) — checklist ส่งงาน Step 0–8 + URL/SHA + หลักฐานรันจริง

---

## ผู้จัดทำ

งานเดี่ยว · ENG29 2121 · Lab 05 + Lab 06
Repository: <https://github.com/Chanchairkorn-bit/Projectlab5>
