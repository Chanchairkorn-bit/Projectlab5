# Lab 05 — design.md

> **โปรเจกต์:** Projectlab5 — JFET Analyzer
> **รายวิชา:** ENG29 2121 Computer Programming for Electrical Engineers
> **เจ้าของโปรเจกต์:** นักศึกษา (งานเดี่ยว) · **AI:** reviewer / ผู้ช่วยเขียนโค้ดตาม design ที่อนุมัติแล้ว
> **อ้างอิง:** [`docs/ideas.md`](ideas.md) (Before AI + AI Review R1–R14)

---

## 1. Problem Statement

นักศึกษาและผู้ตรวจแล็บคำนวณจุดไบแอสของ N-channel JFET ด้วยมือ แล้วพลาดซ้ำ ๆ ใน 4 จุด

1. อ่านกราฟ transfer characteristic ผิด (อ่านค่าที่ V<sub>GS</sub> ผิดตำแหน่ง หรือลากเส้น self-bias ผิด)
2. ไม่ตรวจว่าจุดทำงาน (Q-point) ยังอยู่ในย่าน Saturation หรือหลุดไป Ohmic/Triode แล้ว
3. สับสนหน่วยและเครื่องหมาย (mA กับ Ω, V<sub>P</sub> ติดลบ, V<sub>GSQ</sub> ติดลบ)
4. มองไม่เห็นสมมติฐานของแบบจำลอง จึงไม่รู้ว่าผลที่ได้ใช้ได้แค่ไหน

โปรแกรมนี้แก้ด้วยการรับค่าพารามิเตอร์พร้อมหน่วยที่ชัดเจน คำนวณ Transfer Curve (Shockley) และ
Q-point ของวงจรไบแอส แล้ว **ตรวจย่านการทำงานและรายงาน residual ทุกครั้ง** ก่อนรายงานผล

---

## 2. Scope

### 2.1 In scope

| # | รายการ |
|---|---|
| S1 | N-channel JFET, DC, แบบจำลอง Shockley ในย่าน Saturation |
| S2 | Transfer characteristic I<sub>D</sub>(V<sub>GS</sub>) พร้อมตารางและกราฟ |
| S3 | Self-bias ที่มี R<sub>S</sub> (กรณีหลักของใบงาน) |
| S4 | Fixed gate bias (มีแบตเตอรี่ V<sub>GG</sub>, ไม่มี R<sub>S</sub>) ผ่านสมการร่วม V<sub>GS</sub> = −V<sub>GG</sub> − I<sub>D</sub>R<sub>S</sub> |
| S5 | Q-point, แรงดันทุกโหนด, การตรวจย่าน, residual, คำเตือน |
| S6 | CLI (argparse) + กราฟ PNG + ตาราง CSV + รายงานข้อความ |
| S7 | Validation J1–J7 เทียบกับการคำนวณมือ |
| S8 | (ไม่บังคับ) หน้าเว็บ local เพื่อดูผลแบบกราฟิก ใช้ `http.server` ของ stdlib ไม่เพิ่ม dependency |

### 2.2 Out of scope (จงใจไม่ทำ)

| # | รายการ | เหตุผล |
|---|---|---|
| O1 | P-channel JFET, MOSFET, BJT | คนละอุปกรณ์/คนละสมการ |
| O2 | AC small-signal, ความถี่, transient, Noise | ใบงานเป็น DC |
| O3 | Channel-length modulation (λ), I<sub>GSS</sub>, breakdown, C<sub>iss</sub>/C<sub>rss</sub> | เกินแบบจำลองพื้นฐาน (ระบุเป็นข้อจำกัดแทน) |
| O4 | อุณหภูมิ, การกระจายของ I<sub>DSS</sub>/V<sub>P</sub> ระหว่างอุปกรณ์ | ระบุเป็นข้อจำกัด ไม่จำลอง |
| O5 | Voltage-divider bias / การออกแบบไบแอสอัตโนมัติ | ใบงานกำหนด Self-Bias |
| O6 | ngspice, Flask framework, Playwright, Jupyter, GUI | ไม่อยู่ใน scope; หน้าเว็บ (ถ้าใช้) เป็น `http.server` ล้วนและไม่บังคับ |
| O7 | ดึง datasheet อัตโนมัติ / ต่อฮาร์ดแวร์วัดจริง | ไม่เกี่ยวกับ rubric และเพิ่ม dependency |

---

## 3. Functional Requirements

| ID | Requirement | ตรวจได้จาก |
|---|---|---|
| **FR1** | คำนวณ I<sub>D</sub> = I<sub>DSS</sub>(1 − V<sub>GS</sub>/V<sub>P</sub>)² สำหรับ V<sub>P</sub> ≤ V<sub>GS</sub> ≤ 0 และคืน I<sub>D</sub> = 0 เมื่อ V<sub>GS</sub> ≤ V<sub>P</sub> | J1, J2, J3 |
| **FR2** | แก้สมการไบแอส V<sub>GS</sub> = −V<sub>GG</sub> − I<sub>D</sub>R<sub>S</sub> ร่วมกับ FR1 ด้วยวิธี Bisection บนช่วง [0, I<sub>DSS</sub>] แล้วคืน I<sub>DQ</sub> | J4, J7 |
| **FR3** | รายงาน Q-point ครบ: V<sub>GSQ</sub>, I<sub>DQ</sub>, V<sub>DSQ</sub>, V<sub>D</sub>, V<sub>S</sub> พร้อมหน่วยทุกค่า | J4 |
| **FR4** | คำนวณ V<sub>DS(sat,min)</sub> = V<sub>GSQ</sub> − V<sub>P</sub> และตัดสินย่าน Saturation / Ohmic / Cutoff พร้อมคำเตือนเมื่อโมเดลใช้ไม่ได้ | J4, J5, J7 |
| **FR5** | รายงาน residual r₁ (Shockley) และ r₂ (bias) ทุกครั้ง เพื่อยืนยันความแม่นยำเชิงตัวเลข | J4 |
| **FR6** | สร้างตาราง transfer 201 จุด (V<sub>P</sub> → 0 V), กราฟ I<sub>D</sub>(mA) vs V<sub>GS</sub>(V) พร้อมเส้น self-bias และจุด Q, และ export CSV | ทุกการรัน |
| **FR7** | ปฏิเสธค่าที่ผิดเงื่อนไขพร้อมข้อความชัดเจน: V<sub>P</sub> ≥ 0, I<sub>DSS</sub> ≤ 0, V<sub>DD</sub> ≤ 0, R < 0, V<sub>GG</sub> < 0, V<sub>GS</sub> > 0 | J6 |
| **FR8** | รับหน่วยเข้าแยกต่อค่า (I: A/mA/µA, V: V/mV, R: Ω/kΩ/MΩ) และแปลงเป็น SI ก่อนคำนวณ | Unit tests |
| **FR9** | เลือกหน่วยแสดงผลได้ (กระแส/แรงดัน/ความต้านทาน) และพิมพ์หน่วยกำกับทุกค่า | ทุกการรัน |
| **FR10** | แสดงสมการที่ใช้, สมมติฐาน และรายการข้อจำกัดของแบบจำลองท้ายผลลัพธ์ทุกครั้ง | ทุกการรัน |
| **FR11** | มีคำสั่ง `selftest` รัน J1–J7 เทียบกับการคำนวณมือและสรุป PASS/FAIL | `py run.py selftest` |
| **FR12** | บันทึกผลลง `outputs/` (report.txt, transfer_curve.csv, transfer_curve.png) เพื่อให้ตรวจย้อนหลังได้ | ทุกการรัน |
| **FR13** | (ไม่บังคับ) หน้าเว็บ local แสดงกราฟ Q-point region และคำเตือนชุดเดียวกับ CLI โดยไม่เพิ่ม dependency | `py run.py web` |

---

## 4. Non-Functional Requirements

| ID | Requirement | เกณฑ์วัด |
|---|---|---|
| **NFR1** | ความแม่นยำเชิงตัวเลข | \|r₁\| < 1e-12 A, \|r₂\| < 1e-12 V; J1–J7 คลาดเคลื่อน ≤ 1e-6 แบบ relative |
| **NFR2** | รันซ้ำได้ (reproducibility) | คำสั่งเดียวจบ ไม่ต้องต่อเน็ต ไม่มี random; ผลเดิมทุกครั้ง |
| **NFR3** | ความเร็ว | จบใน < 2 วินาทีบนเครื่องนักศึกษา (201 จุด + PNG) |
| **NFR4** | การแจ้งข้อผิดพลาด | ข้อความบอกค่าที่ผิดและเงื่อนไขที่ถูก, exit code 2, ไม่ crash ด้วย traceback |
| **NFR5** | การบำรุงรักษา | แยกโมดูล model / bias / report / plot / CLI; ฟังก์ชันบริสุทธิ์ ไม่มี global state |
| **NFR6** | พอร์ตได้ | Python ≥ 3.10, dependency เดียวคือ matplotlib, วาดกราฟแบบ headless (Agg) ได้ |
| **NFR7** | ตรวจสอบได้เอง | `py -m unittest discover -s tests` ผ่านทั้งหมดโดยไม่ต้องติดตั้งเพิ่ม |

---

## 5. Acceptance Criteria

ตรวจทุกข้อด้วยคำสั่งที่ระบุ (ผลจริงอยู่ใน [`docs/validation.md`](validation.md))

| ID | เกณฑ์ | คำสั่ง / หลักฐาน |
|---|---|---|
| **AC1** | I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V ที่ V<sub>GS</sub> = 0 V ให้ I<sub>D</sub> = 8 mA (J1) | `py run.py transfer --vgs 0` |
| **AC2** | V<sub>GS</sub> = V<sub>P</sub> ให้ I<sub>D</sub> = 0 และ V<sub>GS</sub> = −2 V ให้ I<sub>D</sub> = 2 mA (J2, J3) | `py run.py transfer --vgs -4`, `--vgs -2` |
| **AC3** | V<sub>DD</sub> = 15 V, R<sub>D</sub> = 2 kΩ, R<sub>S</sub> = 1 kΩ ให้ I<sub>DQ</sub> = 2 mA, V<sub>GSQ</sub> = −2 V, V<sub>DSQ</sub> = 9 V และรายงาน SATURATION (J4) | `py run.py bias` |
| **AC4** | V<sub>DD</sub> = 6 V ต้องได้ V<sub>DS</sub> = 0 V < V<sub>DS(sat)</sub> = 2 V → OHMIC + คำเตือน W3 (J5) | `py run.py bias --vdd 6` |
| **AC5** | V<sub>P</sub> ≥ 0 และ V<sub>GS</sub> > 0 ต้องถูกปฏิเสธด้วยข้อความ ไม่ใช่คำนวณต่อ (J6) | `py run.py bias --vp 2`, `py run.py transfer --vgs 1` |
| **AC6** | โจทย์ Fixed Gate Bias (V<sub>DD</sub> = 16 V, R<sub>D</sub> = 2 kΩ, V<sub>GG</sub> = 2 V, I<sub>DSS</sub> = 10 mA, V<sub>P</sub> = −8 V) ให้ I<sub>DQ</sub> = 5.625 mA, V<sub>DS</sub> = 4.75 V < 6 V → OHMIC + W3 (J7) | `py run.py bias --vdd 16 --rd 2 --rs 0 --vgg 2 --idss 10 --vp -8` |
| **AC7** | ทุกค่าที่แสดงมีหน่วย และรายงานมีสมการ/ข้อจำกัด/residual ครบ | ดู `outputs/report.txt` |
| **AC8** | `selftest` 7/7 PASS และ unittest ผ่านทั้งหมด | `py run.py selftest`, `py -m unittest discover -s tests` |

---

## 6. I/O Contract

### 6.1 Inputs (CLI)

ค่าเริ่มต้นตั้งตามตัวอย่างในใบงาน (R1) และทุกค่ามี unit flag ของตัวเอง

| ชื่อ | flag | หน่วยที่รับ | ค่าเริ่มต้น | เงื่อนไข | SI ภายใน |
|---|---|---|---|---|---|
| I<sub>DSS</sub> | `--idss` / `--idss-unit` | A, mA, µA | `8` `ma` | > 0 | A |
| V<sub>P</sub> | `--vp` / `--vp-unit` | V, mV | `-4` `v` | **< 0** | V |
| V<sub>DD</sub> | `--vdd` / `--vdd-unit` | V, mV | `15` `v` | > 0 | V |
| R<sub>D</sub> | `--rd` / `--rd-unit` | Ω, kΩ, MΩ | `2` `kohm` | ≥ 0 | Ω |
| R<sub>S</sub> | `--rs` / `--rs-unit` | Ω, kΩ, MΩ | `1` `kohm` | ≥ 0 | Ω |
| R<sub>G</sub> | `--rg` / `--rg-unit` | Ω, kΩ, MΩ | `1` `mohm` | ≥ 0 | Ω (ไม่มีผลต่อ DC) |
| V<sub>GG</sub> | `--vgg` / `--vgg-unit` | V, mV | `0` `v` | ≥ 0 | V |
| V<sub>GS</sub> (ตรวจเดี่ยว) | `--vgs` / `--vgs-unit` | V, mV | – | V<sub>P</sub> ≤ V<sub>GS</sub> ≤ 0 | V |

> หมายเหตุ: `mohm` หมายถึง **mega-ohm (MΩ)** ไม่ใช่ milli-ohm; ตัวต้านทาน 2 Ω ต้องเขียน `--rd 2 --rd-unit ohm`

### 6.2 Outputs

| ปริมาณ | สัญลักษณ์ | หน่วยที่แสดง | สมการ |
|---|---|---|---|
| กระแสเดรนที่ Q | I<sub>DQ</sub> | A / mA / µA | รากของ f(I<sub>D</sub>) = I<sub>DSS</sub>(1 − V<sub>GS</sub>/V<sub>P</sub>)² − I<sub>D</sub> |
| แรงดันเกต-ซอร์ส | V<sub>GSQ</sub> | V / mV | −V<sub>GG</sub> − I<sub>DQ</sub>R<sub>S</sub> |
| แรงดันเดรน-ซอร์ส | V<sub>DSQ</sub> | V / mV | V<sub>DD</sub> − I<sub>DQ</sub>(R<sub>D</sub> + R<sub>S</sub>) |
| แรงดันเดรน | V<sub>D</sub> | V / mV | V<sub>DD</sub> − I<sub>DQ</sub>R<sub>D</sub> |
| แรงดันซอร์ส | V<sub>S</sub> | V / mV | I<sub>DQ</sub>R<sub>S</sub> |
| เกณฑ์ Saturation | V<sub>DS(sat,min)</sub> | V / mV | V<sub>GSQ</sub> − V<sub>P</sub> |
| ย่านการทำงาน | region | – | Saturation / Ohmic / Cutoff (ดู §8.2) |
| Residual Shockley | r₁ | A (scientific) | I<sub>DQ</sub> − I<sub>DSS</sub>(1 − V<sub>GSQ</sub>/V<sub>P</sub>)² |
| Residual bias | r₂ | V (scientific) | V<sub>GSQ</sub> + V<sub>GG</sub> + I<sub>DQ</sub>R<sub>S</sub> |
| ตาราง transfer | (V<sub>GS</sub>, I<sub>D</sub>) | V, A/mA | FR1 ที่ 201 จุด |

**Exit codes:** `0` สำเร็จ · `2` ค่าอินพุต/จุดทำงานนอกเงื่อนไข (พิมพ์ `ERROR: ...`) · `1` selftest มีเคส FAIL

---

## 7. Architecture & Data Flow

```
                    ┌──────────────────────────────────────────┐
   argv ───────────►│ src/cli.py       argparse + unit parsing │
                    │  bias | transfer | selftest              │
                    └───────────────┬──────────────────────────┘
                                    │ SI values (A, V, Ω)
                                    ▼
                    ┌──────────────────────────┐
                    │ src/units.py             │  A/mA/µA, V/mV,
                    │ to_si / fmt / fmt_sci    │  Ω/kΩ/MΩ  ──► SI only
                    └───────────────┬──────────┘
                                    ▼
        ┌───────────────────────────────────────────────┐
        │ src/jfet_model.py     JFET(idss, vp)          │
        │  id_at(vgs)  ·  transfer_table(points)        │
        │  ModelError ถ้า VGS > 0 หรือ VP ≥ 0            │
        └───────────────────────┬───────────────────────┘
                                ▼
        ┌───────────────────────────────────────────────┐
        │ src/bias.py           solve(vdd, rd, rs, vgg) │
        │  Bisection บน [0, IDSS] → IDQ                 │
        │  Q-point · region · residuals · warnings      │
        └───────┬───────────────────────┬───────────────┘
                ▼                       ▼
   ┌────────────────────┐   ┌──────────────────────────────┐
   │ src/report.py      │   │ src/plot.py                  │
   │ build_report()     │   │ save_transfer_plot() (Agg)   │
   │ write_transfer_csv │   │ curve + bias line + Q marker │
   └─────────┬──────────┘   └──────────────┬───────────────┘
             ▼                             ▼
   outputs/report.txt                 outputs/transfer_curve.png
   outputs/transfer_curve.csv
```

**Data flow (สั้น ๆ):** CLI → แปลงหน่วยเป็น SI → สร้าง `JFET` → `solve()` หา Q-point + ตรวจย่าน
→ `report`/`plot` แปลงกลับเป็นหน่วยที่ผู้ใช้เลือก → เขียน `outputs/`

**Optional web preview:** `src/web.py` (`py run.py web`) เรียก `bias.solve()` และ
`plot.save_transfer_plot()` ชุดเดียวกับ CLI แล้ว render เป็น HTML ด้วย `http.server` ของ stdlib
จึงไม่เพิ่ม dependency และผลลัพธ์ตรงกับ CLI เสมอ

| โมดูล | หน้าที่ | ไม่ทำอะไร |
|---|---|---|
| `units.py` | แปลงหน่วย, format ตัวเลข | ไม่คำนวณไฟฟ้า |
| `jfet_model.py` | Shockley transfer + ตรวจขอบเขต V<sub>GS</sub> | ไม่รู้จัก R<sub>D</sub>/R<sub>S</sub>/V<sub>DD</sub> |
| `bias.py` | แก้สมการไบแอส, Q-point, ย่าน, residual, warnings | ไม่จัดรูปแบบข้อความ/ไม่วาดกราฟ |
| `report.py` | ข้อความรายงาน + CSV | ไม่แก้ค่าที่คำนวณแล้ว |
| `plot.py` | กราฟ PNG (headless) | ไม่คำนวณ Q-point เอง |
| `cli.py` | argparse, unit flags, เขียนไฟล์, exit code | ไม่มีสมการทางไฟฟ้า |
| `web.py` | (ไม่บังคับ) หน้าเว็บ local เรียก `solve()` + `save_transfer_plot()` ชุดเดิม | ไม่คำนวณไฟฟ้าใหม่เอง |
| `cases.py` | J1–J7 (expected จากมือ vs observed) | ไม่ผูกกับ CLI |

---

## 8. Equations & Validity Rules

### 8.1 สมการ

```
Shockley      ID  = IDSS (1 − VGS/VP)²            (VP ≤ VGS ≤ 0, VP < 0)
Cutoff        VGS ≤ VP      → ID = 0
Bias          VG  = −VGG ;  VS = ID·RS ;  VGS = −VGG − ID·RS
Drain         VD  = VDD − ID·RD ;  VDS = VDD − ID(RD + RS)
Saturation    VDS ≥ VGS − VP
Residuals     r1 = IDQ − IDSS(1 − VGSQ/VP)² ;  r2 = VGSQ + VGG + IDQ·RS
```

กรณี Self-Bias (V<sub>GG</sub> = 0) สมการรวมคือ I<sub>D</sub> = I<sub>DSS</sub>(1 + I<sub>D</sub>R<sub>S</sub>/V<sub>P</sub>)²
ซึ่งเป็นสมการกำลังสองและมี 2 ราก (ดูการเลือกรากใน `validation.md` J4)

### 8.2 กติกาการตัดสินย่าน

| เงื่อนไข | region | ผล |
|---|---|---|
| I<sub>DQ</sub> ≈ 0 หรือ V<sub>GSQ</sub> ≤ V<sub>P</sub> | `cutoff` | I<sub>D</sub> = 0, แจ้งว่า channel ปิด |
| V<sub>DSQ</sub> ≥ V<sub>DS(sat,min)</sub> | `saturation` | โมเดลใช้ได้ |
| V<sub>DSQ</sub> < V<sub>DS(sat,min)</sub> | `ohmic` | **โมเดลใช้ไม่ได้** — ห้ามเชื่อ I<sub>DQ</sub> |

### 8.3 Warning codes

| code | เงื่อนไข | ความหมาย |
|---|---|---|
| W1 | R<sub>S</sub> = 0 และ V<sub>GG</sub> = 0 | ไม่มีไบแอสเลย (V<sub>GS</sub> = 0, I<sub>D</sub> = I<sub>DSS</sub>) |
| W2 | R<sub>S</sub> = 0, V<sub>GG</sub> > 0 | Fixed gate bias — ไม่มี feedback จาก R<sub>S</sub> |
| W3 | region = ohmic | V<sub>DS</sub> < V<sub>DS(sat,min)</sub> → โมเดลไม่ใช้ |
| W4 | V<sub>DS(sat,min)</sub> ≤ V<sub>DSQ</sub> < V<sub>DS(sat,min)</sub> + 0.5 V | อยู่ใกล้ขอบ Saturation |
| W5 | V<sub>DSQ</sub> ≤ 0 V | จุดทำงานไม่สมเหตุสมผล (V<sub>D</sub> ไม่สูงกว่า V<sub>S</sub>) |
| W6 | V<sub>GSQ</sub> − V<sub>P</sub> < 0.1 V | ใกล้ Cutoff — ไวต่อการกระจายของ I<sub>DSS</sub>/V<sub>P</sub> |

### 8.4 วิธีแก้สมการ (เลือกใช้ Bisection)

f(I<sub>D</sub>) = I<sub>DSS</sub>(1 + (V<sub>GG</sub> + I<sub>D</sub>R<sub>S</sub>)/V<sub>P</sub>)² − I<sub>D</sub>
เป็นฟังก์ชัน **ลดลงอย่างเดียว (strictly decreasing)** บน [0, I<sub>DSS</sub>] เมื่อ V<sub>P</sub> < 0,
V<sub>GG</sub> ≥ 0, R<sub>S</sub> ≥ 0 และ f(0) > 0, f(I<sub>DSS</sub>) ≤ 0
จึงมีรากเดียวในช่วงนี้ — Bisection 300 รอบ, หยุดเมื่อความกว้างช่วง ≤ 1e-15·max(1, I<sub>DSS</sub>)

---

## 9. Design Decisions (สรุปจากการ review ใน `ideas.md`)

| # | การตัดสินใจ | ที่มา |
|---|---|---|
| D1 | ค่าเริ่มต้นตามใบงาน (8 mA, −4 V, 15 V, 2 kΩ, 1 kΩ, 1 MΩ) | R1 |
| D2 | รับ R<sub>G</sub> แต่ระบุว่าไม่มีผลต่อ Q-point (I<sub>G</sub> ≈ 0) | R2 |
| D3 | บังคับ V<sub>P</sub> < 0, R<sub>S</sub> = 0 คำนวณได้แต่เตือน | R3, R4 |
| D4 | เตือน Ohmic (W3) และเตือนซ้ำเมื่อใกล้ขอบ 0.5 V (W4) | R5 |
| D5 | Bisection + residual r₁, r₂ | R6, R7 |
| D6 | 201 จุด, CSV + PNG, CLI ไม่ใช้ Flask | R8, R11 |
| D7 | หน่วยแยกทุกค่า + แสดง SI กำกับ | R9 |
| D8 | Acceptance ผูกกับ J1–J7 | R12, R14 |
| D9 | สมการร่วม V<sub>GS</sub> = −V<sub>GG</sub> − I<sub>D</sub>R<sub>S</sub> ครอบ Self-Bias และ Fixed Gate Bias | R13 |

---

## 10. Risks & Mitigations

| ความเสี่ยง | ผล | มาตรการ |
|---|---|---|
| ผู้ใช้กรอก mA แต่ใส่ค่า R เป็น Ω | ผลผิดหลักพัน | บังคับ unit flag แยกทุกค่า + แสดงค่า SI กำกับทุกครั้ง |
| รายงาน Q-point ที่หลุดย่าน | คะแนน verification หาย | ตรวจ V<sub>DS</sub> ≥ V<sub>GS</sub> − V<sub>P</sub> ก่อนสรุป + W3/W4 |
| เลือกรากผิดจากสมการกำลังสอง | I<sub>DQ</sub> ผิด | ใช้ Bisection บนช่วงที่พิสูจน์แล้วว่ามีรากเดียว + residual ยืนยัน |
| ค่า I<sub>DSS</sub>, V<sub>P</sub> จาก datasheet ไม่ตรงอุปกรณ์จริง | คลาดเคลื่อนสูง | ระบุเป็นข้อจำกัดในรายงานทุกครั้ง |
| แก้โค้ดแล้วผลเพี้ยน | regression | `py run.py selftest` + unittest 15 เคส |

---

## 11. Approval

> **Design reviewed and approved by me**
>
> ชื่อ: นาย ชาญไชยกรณ์ คานกลาง  วันที่: 15/12/2026
>
> _(นักศึกษาเซ็น/ยืนยันด้วยตนเองหลังอ่าน FR, NFR, Acceptance Criteria และ I/O Contract ข้างต้น)_

---

# 12. Lab 06 extension — FET Bias & Q-Point Analyzer (Web UI)

> วันที่: 22/12/2026 · ต่อยอดจาก Lab 05 ใน repo เดิม · ของเดิมทั้งหมด (CLI, `selftest`, `web` port 8000) คงไว้ไม่เปลี่ยนพฤติกรรม

## 12.1 Problem

นักศึกษาต้องวิเคราะห์ DC operating point ของ FET หลายตระกูลและหลายวิธีไบแอสด้วยมือทุกครั้ง ซึ่งพลาดง่าย 3 จุด:
(1) ใช้สมการผิดตระกูล (JFET/d-MOSFET ใช้ Shockley แต่ e-MOSFET ใช้ threshold law),
(2) เลือกรากกำลังสองผิดราก (เช่น EE03 ได้ราก −8.87 V ที่อยู่นอกขอบเขต),
(3) รายงาน Q-point ทั้งที่ V<sub>DS</sub> ต่ำกว่า V<sub>DS(sat)</sub> (ohmic) หรืออุปกรณ์ cutoff
จึงต้องมี Web UI ที่คำนวณจากสมการจริง วาดกราฟให้เห็นความหมาย และปฏิเสธเมื่อแบบจำลองไม่ครอบคลุม

## 12.2 Scope

- **ในขอบเขต:** N-channel DC, 3 ตระกูล (JFET, d-MOSFET, e-MOSFET) × 4 วิธีไบแอส (fixed, self, divider, feedback) = 9 เคส EE01–EE09, กราฟ 2 แผง, node voltages, สถานะ/คำเตือน, รากที่รับ/ทิ้ง, parameter sweep ±20 %, schematic SVG, หน้าเว็บ local (stdlib)
- **นอกขอบเขต:** AC/small-signal, ความถี่, อุณหภูมิ, P-channel, breakdown, channel-length modulation, การวัดจริง, ระบบ multi-user/ฐานข้อมูล

## 12.3 Functional requirements (FR)

| ID | ข้อกำหนด |
|---|---|
| F6-1 | รับ input: FET family, bias method, VDD, RD, RS, RG, R1, R2, VGG, IDSS, VP, VT, K พร้อมหน่วยแยกทุกช่อง |
| F6-2 | แสดงเฉพาะช่องที่มีในวงจรจริง (fixed/feedback ไม่มี RS; divider มี R1/R2; JFET/d-MOS แสดง IDSS/VP; e-MOS แสดง VT/K) |
| F6-3 | แก้ค่าใด ๆ แล้ว re-solve ทันทีโดยไม่ต้องสร้างเคสใหม่ |
| F6-4 | คำนวณ IDQ, VGSQ, VDSQ, VG, VS, VD, VDS(sat,min) + residual |
| F6-5 | แสดงขั้นตอนการแทนค่าและตารางราก accepted/rejected พร้อมเหตุผล |
| F6-6 | ตรวจย่าน Saturation/Ohmic/Cutoff/Input invalid/No root และออก warning W1–W10 |
| F6-7 | วาดกราฟ 2 แผงจาก Q-point เดียวกัน: (A) transfer × bias line, (B) load line + saturation boundary |
| F6-8 | Parameter sweep ±20 % (5 ค่า) พร้อมตาราง + กราฟ |
| F6-9 | Schematic SVG ตามตระกูลอุปกรณ์และวิธีไบแอส |
| F6-10 | ปุ่ม EE01–EE09 เรียกเคสตามใบงาน; CLI `fet` / `ee`; `selftest` และ `web` ของ Lab 05 ยังทำงาน |
| F6-11 | หน้าเว็บอธิบายเหตุผล (verdict, root reason, hint เรื่อง RG/divider) |

## 12.4 Non-functional requirements (NFR)

| ID | ข้อกำหนด |
|---|---|
| N6-1 | Python standard library สำหรับเว็บ (ไม่เพิ่ม Flask/JS framework); dependency เดียวคือ matplotlib ที่มีอยู่แล้ว |
| N6-2 | ตัวเลขทุกจุดในหน้าเว็บ/กราฟมาจาก object `QPoint` เดียวกัน (ER-03) |
| N6-3 | Residual ของสมการอุปกรณ์และไบแอส < 1e-12 |
| N6-4 | ข้อผิดพลาดอินพุต → HTTP 400 + ข้อความที่อ่านเข้าใจ ไม่มี traceback |
| N6-5 | หน้าเว็บ render เสร็จภายในไม่กี่วินาทีในเครื่อง local (matplotlib Agg headless) |
| N6-6 | โค้ดแยกโมดูลตามหน้าที่ ทดสอบอัตโนมัติได้ |

## 12.5 Acceptance criteria (AC)

| ID | เกณฑ์ | หลักฐาน |
|---|---|---|
| A6-1 | EE01–EE09 ครบและ PASS ทั้ง 9 | `py run.py ee`, `tests/test_fet.py::ReferenceCaseTests` |
| A6-2 | X1–X5 (cutoff / input invalid / ohmic / rejected root / no bias) ถูกปฏิเสธหรือเตือน ไม่ยืนยัน Q-point | `run_limits()`, badge บนหน้าเว็บ |
| A6-3 | กราฟ 2 แผงมีจุด Q ตรงกับตัวเลข และไม่เอา Shockley ไปทับ load line | `src/fetplot.py`, `outputs/lab06/*.png` |
| A6-4 | Sweep เปลี่ยน Q-point จริงและสถานะต่อแถวถูกต้อง | หน้าเว็บส่วน 6, §6 `lab06-validation.md` |
| A6-5 | อินพุตผิด (เช่น VP = +2 V) → HTTP 400 + ข้อความ ไม่ crash | `tests/test_fet.py::WebLogicTests::test_bad_input_returns_400` |
| A6-6 | Lab 05 ไม่เสียหาย (selftest 7/7 + unittest 15 เดิม + `web` port 8000) | `py run.py selftest`, `py -m unittest`, `py run.py web --port 8000` |

## 12.6 I/O contract (Lab 06)

| Input | หน่วยที่รับ | เงื่อนไข |
|---|---|---|
| `device` | `jfet` / `dmos` / `emos` | ต้องเป็นหนึ่งในสาม |
| `method` | `fixed` / `self` / `divider` / `feedback` | e-MOS self อนุญาตแต่เตือน W9 |
| VDD | V, mV | > 0 |
| RD | kohm, ohm | ≥ 0 (feedback ต้อง > 0) |
| RS | kohm, ohm | ≥ 0 (self ต้อง > 0); fixed/feedback = 0 เสมอ |
| RG | mohm, kohm, ohm | ≥ 0; ไม่มีผล DC |
| R1, R2 | kohm, ohm | > 0 เมื่อ divider |
| VGG | V, mV | มีเครื่องหมาย (JFET ต้อง ≤ 0) |
| IDSS | mA, A, uA | > 0 (JFET/d-MOS) |
| VP | V, mV | < 0 (JFET/d-MOS) |
| VT | V, mV | ≥ 0 (e-MOS) |
| K | mA/V², A/V² | > 0 (e-MOS) |

Output ต่อการ solve: `status` (`saturation`/`ohmic`/`cutoff`/`invalid`/`no_root`), `status_short` (`MODEL_VALID`/`REGION_FAIL`/`CUTOFF`/`INPUT_INVALID`/`NO_ROOT`), `model_applicable`, `idq` (mA แสดงผล), `vgsq`, `vdsq`, `vg`, `vs`, `vd`, `vds_sat_min`, `a`, `b`, `residual_device`, `residual_bias`, `iterations`, `roots[]`, `warnings[]`, `steps()`, และกราฟ PNG ที่สร้างจาก object นี้

## 12.7 Architecture / data flow (Lab 06)

```text
FETDevice (fet_device.py)            BiasSpec (fetbias.py)
  id_at(VGS), gate_window()            a = VGS(ID=0), b = V per A
  vds_sat(VGS), transfer_table()       VGS = A - B*ID  (4 วิธีลดรูปเป็นเส้นเดียว)
        \                                  /
         +------------ solve_q() ----------+        (bisection on VGS: g(VGS) = VGS + B*ID(VGS) - A)
                          |
                       QPoint
        +-----------------+------------------+------------------+-----------------+
        |                 |                  |                  |                 |
   fetplot.save_*    fetreport.build   schematic.build_svg  fetweb HTML      ee_cases (EE01-09, X1-X5)
   (PNG 2 panels)    (CLI text)       (SVG 12 combos)      (HTML page)      (validation table)
```

- **`fet_device.py`** — 3 ตระกูลในคลาสเดียว: `id_at`, `gate_window`, `vds_sat`, `transfer_table`, `cutoff_note`, ป้ายชื่อ; ตรวจ VP < 0, IDSS > 0, K > 0, VT ≥ 0, JFET VGS > 0 → `ModelError`
- **`fetbias.py`** — `BiasSpec` (ตรวจ RD/RS/R1/R2/RG และเงื่อนไข self/feedback), `analytic_roots` (คำนวณราก quadratic ทั้งสองเพื่อรายงานรากที่ถูกทิ้ง), `solve_q` (bisection บน VGS + สถานะ + warning W1–W10), `sweep`
- **`ee_cases.py`** — 9 เคสตามใบงาน + 5 limit cases
- **`fetplot.py`** — `save_qpoint_plot` (2 แผง), `save_sweep_plot`
- **`schematic.py`** — `build_svg(kind, method, vdd_text)` 12 แบบ
- **`fetweb.py`** — `ThreadingHTTPServer`, GET `/` (EE02), GET `/health`, POST `/solve`; `_parse()` แปลงหน่วย → SI; `_solve_form()` สร้างหน้า
- **`cli.py`** — เพิ่ม `fet`, `ee`, `fetweb`; ของเดิม `bias`, `transfer`, `selftest`, `web` ไม่แตะ

## 12.8 Key design decisions (Lab 06)

| ID | การตัดสินใจ | เหตุผล |
|---|---|---|
| D6-1 | ลดรูป bias ทุกวิธีเป็น VGS = A − B·ID | โค้ดแก้จุดเดียว ครอบ 4 วิธี และตรวจ A/B ต่อวิธีได้ตรง ๆ |
| D6-2 | Bisection บน VGS ในช่วง gate window แทนการแก้ quadratic ตรง ๆ | ฟังก์ชันเพิ่มอย่างเดียว → มีรากเดียวในช่วงที่โมเดลใช้ได้; quadratic แยกไว้แค่รายงานรากที่ถูกทิ้ง |
| D6-3 | fixed/feedback บังคับ RS = 0 และซ่อนช่อง | ตรงกับใบงาน (source grounded) กันผู้ใช้กรอกค่าที่ไม่มีความหมาย |
| D6-4 | d-MOSFET ใช้สมการเดียวกับ JFET แต่ขยาย gate window ถึง −VP และเตือน W8 เมื่อ VGS > 0.5 V | รองรับ VGS บวกตามใบงาน EE04/EE06 โดยไม่ซ่อนข้อจำกัดทางกายภาพ |
| D6-5 | e-MOSFET ใช้ K เป็น A/V² ภายใน (รับ mA/V² ที่ UI) | หน่วย SI ภายในเหมือน Lab 05 |
| D6-6 | กราฟ 2 แผงคนละระนาบ (VGS–ID และ VDS–ID) | หลีกเลี่ยงการเอา Shockley ไปทับ load line ตาม ER-04 |
| D6-7 | `QPoint` เดียวสร้างทั้ง HTML, PNG, CLI text | ตัวเลข/กราฟ/สถานะไม่ขัดกัน (ER-03) |
| D6-8 | สถานะ 5 แบบ + `model_applicable` + warnings W1–W10 | ER-02 ตรวจได้ด้วย test และตา |
| D6-9 | เว็บใช้ `http.server` + HTML server-rendered + inline SVG + base64 PNG | ไม่เพิ่ม dependency, debug ง่าย, ทำงานได้โดยไม่ต้องใช้ JS |
| D6-10 | sweep เฉพาะพารามิเตอร์ที่มีในวงจร และ default = RS (self) / VGG (fixed) / VDD | ให้เห็นการขยับของ Q-point ทันที |

## 12.9 Risks (Lab 06)

| ความเสี่ยง | มาตรการ |
|---|---|
| ผู้ใช้กรอก VGS บวกให้ JFET | ตรวจก่อนคำนวณ → `INPUT_INVALID` + W7 + step box แจ้งเหตุผล |
| ผู้ใช้เชื่อ IDQ ในย่าน ohmic | `REGION_FAIL` + W3 + verdict "cannot confirm a Q-point" + แรเงา Ohmic บนกราฟ |
| รากที่สองถูกนำไปใช้ | bisection บน VGS ภายใน window + ตาราง root แสดงรากที่ถูกทิ้งพร้อมเหตุผล |
| ตัวเลขบนหน้าเว็บกับกราฟไม่ตรงกัน | สร้างทั้งคู่จาก `QPoint` เดียวกัน + residual < 1e-12 + unittest |
| แก้โค้ด Lab 06 แล้วกระทบ Lab 05 | แยกโมดูลใหม่ทั้งหมด; `py run.py selftest` 7/7 + unittest เดิม 15 เคสยังผ่าน |

## 12.10 Approval (Lab 06)

> **Design reviewed and approved by me**
>
> ชื่อ: นาย ชาญไชยกรณ์ คานกลาง  วันที่: 22/12/2026
>
> _(นักศึกษาเซ็น/ยืนยันด้วยตนเองหลังอ่าน FR, NFR, Acceptance Criteria และ I/O Contract ของ Lab 06 ข้างต้น)_
