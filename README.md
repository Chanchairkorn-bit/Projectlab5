# Projectlab5 — JFET Analyzer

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
py run.py selftest                  # 7/7 cases PASS
py -m unittest discover -s tests    # 15 tests OK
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

> ช่อง **VGS** คือแรงดันไบแอสเกต (ใส่ `-2` หรือ `2` ก็ได้; `0` = self-bias)
> เมื่อ R<sub>S</sub> > 0 ค่า V<sub>GS</sub> จริงถูกคำนวณจาก V<sub>GS</sub> = −V<sub>GG</sub> − I<sub>D</sub>R<sub>S</sub>
> โปรแกรมจะขึ้นคำเตือน W7 ให้เห็นชัดเจน

> หน้าเว็บเรียกใช้ `solve()` / `save_transfer_plot()` ชุดเดียวกับ CLI ผลจึงตรงกันเสมอ
> และไม่ต้องติดตั้ง Flask

---

## โครงสร้างโปรเจกต์

```text
Projectlab5/
├── run.py                  # entry point: py run.py ...
├── requirements.txt        # matplotlib>=3.8
├── src/
│   ├── cli.py              # argparse, unit flags, เขียนไฟล์, exit code
│   ├── units.py            # แปลงหน่วย → SI, format ตัวเลข
│   ├── jfet_model.py       # Shockley transfer model + ตรวจขอบเขต VGS
│   ├── bias.py             # Bisection solver, Q-point, region, residual, warnings
│   ├── report.py           # รายงานข้อความ + CSV
│   ├── plot.py             # กราฟ PNG (matplotlib Agg, headless)
│   ├── web.py              # (ไม่บังคับ) หน้าเว็บ local ด้วย http.server
│   └── cases.py            # validation J1–J7 (expected จากมือ)
├── tests/test_jfet.py      # unittest 15 เคส
├── docs/
│   ├── ideas.md            # Before AI + AI Review R1–R14 + การตัดสินใจ
│   ├── design.md           # FR/NFR/Acceptance/IO contract/architecture
│   ├── validation.md       # J1–J7 + การคำนวณมือ + ผลรันจริง
│   └── submission.md       # checklist ส่งงาน Step 0–8 + URL/SHA
└── outputs/                # report.txt, transfer_curve.csv, transfer_curve.png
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
- [`docs/validation.md`](docs/validation.md) — J1–J7 (Input → Expected → Observed → PASS/FAIL)
- [`docs/submission.md`](docs/submission.md) — checklist ส่งงาน Step 0–8 + URL/SHA + หลักฐานรันจริง

---

## ผู้จัดทำ

งานเดี่ยว · ENG29 2121 · Lab 05
Repository: <https://github.com/Chanchairkorn-bit/Projectlab5>
