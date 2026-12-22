# Lab 06 — lab06-validation.md

> **โปรเจกต์:** Projectlab5 — Lab 06: FET Bias & Q-Point Analyzer (Web UI)
> **ชื่อ-นามสกุล:** นาย ชาญไชยกรณ์ คานกลาง
> **วันที่ทดสอบ:** 22 ธันวาคม 2026
> **สภาพแวดล้อม:** Windows, Python 3.14.2, matplotlib 3.11.2 (headless `Agg`), `http.server` ของ Python มาตรฐาน
> **หลักการ:** ทุกเคสมี **Expected จากการคำนวณมือก่อน** แล้วจึงเทียบกับ **Observed จากโปรแกรม**
> ถ้าแบบจำลองไม่ครอบคลุมสภาพใด โปรแกรมต้อง **ปฏิเสธหรือเตือน** ไม่ยืนยันว่า Q-point ใช้ได้ (ER-02)

---

## 1. วิธีรันซ้ำ

```powershell
py run.py ee                          # EE01–EE09 + model-limit cases X1–X5 (9/9 + 5/5 PASS)
py run.py fetweb --port 8001          # Lab 06 Web UI  ->  http://127.0.0.1:8001/
py run.py fet --device emos --bias feedback --vdd 12 --rd 2 --vt 2 --k 1   # CLI เทียบเคียง
py -m unittest discover -s tests      # automated tests 40 เคส (Lab 05 15 + Lab 06 25)
```

ผลรันล่าสุด: **`EE cases: 9/9 PASS | limit cases: 5/5 PASS`**, **`Ran 40 tests ... OK`**, `py run.py selftest` 7/7 PASS (Lab 05 ไม่เสียหาย)

ไฟล์ที่ได้จากการรัน: `outputs/lab06/ee01.png`–`ee09.png` (กราฟ 2 แผงต่อเคส), `outputs/lab06/x1.png`–`x5.png` (limit cases), `outputs/lab06/sweep_ee02_rs.png` และ `outputs/lab06/<device>_<bias>.png` / `.txt` (จากคำสั่ง `fet`)

---

## 2. Coverage — EE01–EE09 ครบ 3 ตระกูล × 4 วิธีไบแอส

| Case | ครอบคลุม | วงจร | Expected (คำนวณมือ) | Observed (โปรแกรม) | ผล |
|---|---|---|---|---|---|
| **EE01** | JFET × Fixed | V<sub>DD</sub> 15 V, R<sub>D</sub> 2 kΩ, R<sub>S</sub> = 0, V<sub>GG</sub> = −2 V, I<sub>DSS</sub> 8 mA, V<sub>P</sub> −4 V | I<sub>DQ</sub> 2.000 mA, V<sub>GSQ</sub> −2.000 V, V<sub>DSQ</sub> 11.000 V, Saturation | `2.0000 mA, −2.0000 V, 11.0000 V, SATURATION` | **PASS** |
| **EE02** | JFET × Self | V<sub>DD</sub> 15 V, R<sub>D</sub> 2 kΩ, R<sub>S</sub> 1 kΩ, I<sub>DSS</sub> 8 mA, V<sub>P</sub> −4 V | I<sub>DQ</sub> 2.000 mA, V<sub>GSQ</sub> −2.000 V, V<sub>DSQ</sub> 9.000 V, Saturation | `2.0000 mA, −2.0000 V, 9.0000 V, SATURATION` | **PASS** |
| **EE03** | JFET × Divider | V<sub>DD</sub> 15 V, R<sub>D</sub> 1 kΩ, R<sub>S</sub> 1 kΩ, R1 400 kΩ, R2 100 kΩ | I<sub>DQ</sub> 4.127 mA, V<sub>GSQ</sub> −1.127 V, V<sub>DSQ</sub> 6.746 V, Saturation | `4.1270 mA, −1.1270 V, 6.7460 V, SATURATION` | **PASS** |
| **EE04** | d-MOSFET × Fixed (V<sub>GS</sub> > 0) | V<sub>DD</sub> 15 V, R<sub>D</sub> 0.5 kΩ, R<sub>S</sub> = 0, V<sub>GG</sub> = +1 V, I<sub>DSS</sub> 8 mA, V<sub>P</sub> −4 V | I<sub>DQ</sub> 12.500 mA, V<sub>GSQ</sub> +1.000 V, V<sub>DSQ</sub> 8.750 V, Saturation | `12.5000 mA, +1.0000 V, 8.7500 V, SATURATION` | **PASS** |
| **EE05** | d-MOSFET × Self | V<sub>DD</sub> 15 V, R<sub>D</sub> 1 kΩ, R<sub>S</sub> 0.5 kΩ, I<sub>DSS</sub> 8 mA, V<sub>P</sub> −4 V | I<sub>DQ</sub> 3.056 mA, V<sub>GSQ</sub> −1.528 V, V<sub>DSQ</sub> 10.416 V, Saturation | `3.0557 mA, −1.5279 V, 10.4164 V, SATURATION` | **PASS** |
| **EE06** | d-MOSFET × Divider | V<sub>DD</sub> 15 V, R<sub>D</sub> 0.5 kΩ, R<sub>S</sub> 0.2 kΩ, R1 400 kΩ, R2 100 kΩ | I<sub>DQ</sub> 11.266 mA, V<sub>GSQ</sub> +0.747 V, V<sub>DSQ</sub> 7.114 V, Saturation | `11.2660 mA, +0.7468 V, 7.1138 V, SATURATION` | **PASS** |
| **EE07** | e-MOSFET × Fixed | V<sub>DD</sub> 15 V, R<sub>D</sub> 2 kΩ, V<sub>GG</sub> = +4 V, V<sub>T</sub> 2 V, K 1 mA/V² | I<sub>DQ</sub> 4.000 mA, V<sub>GSQ</sub> +4.000 V, V<sub>DSQ</sub> 7.000 V, Saturation | `4.0000 mA, +4.0000 V, 7.0000 V, SATURATION` | **PASS** |
| **EE08** | e-MOSFET × Divider | V<sub>DD</sub> 15 V, R<sub>D</sub> 2 kΩ, R<sub>S</sub> 0.5 kΩ, R1 200 kΩ, R2 100 kΩ, V<sub>T</sub> 2 V, K 0.5 mA/V² | I<sub>DQ</sub> 2.000 mA, V<sub>GSQ</sub> +4.000 V, V<sub>DSQ</sub> 10.000 V, Saturation | `2.0000 mA, +4.0000 V, 10.0000 V, SATURATION` | **PASS** |
| **EE09** | e-MOSFET × Feedback | V<sub>DD</sub> 12 V, R<sub>D</sub> 2 kΩ, R<sub>G</sub> 1 MΩ, V<sub>T</sub> 2 V, K 1 mA/V² | I<sub>DQ</sub> 4.000 mA, V<sub>GSQ</sub> +4.000 V, V<sub>DSQ</sub> 4.000 V, Saturation | `4.0000 mA, +4.0000 V, 4.0000 V, SATURATION` | **PASS** |

> EE01 และ EE05 เป็นค่าที่นักศึกษาเลือกเองตามที่ใบงานเปิดช่องให้ ส่วนเคสอื่นใช้ค่าตามใบงาน
> ทุกเคสตรวจทั้ง I<sub>DQ</sub>, V<sub>GSQ</sub>, V<sub>DSQ</sub>, สถานะย่าน, V<sub>G</sub>/V<sub>S</sub>/V<sub>D</sub> และ residual ของสมการทั้งสอง (< 1e-12)

**ตาราง node voltages (จากโปรแกรม, โวลต์เทียบกราวด์):**

| Case | V<sub>G</sub> | V<sub>S</sub> = I<sub>DQ</sub>R<sub>S</sub> | V<sub>D</sub> = V<sub>DD</sub> − I<sub>DQ</sub>R<sub>D</sub> | V<sub>GSQ</sub> = V<sub>G</sub> − V<sub>S</sub> | V<sub>DSQ</sub> | V<sub>DS(sat,min)</sub> | สถานะ |
|---|---|---|---|---|---|---|---|
| EE01 | −2.0000 | 0.0000 | 11.0000 | −2.0000 | 11.0000 | 2.0000 | SATURATION |
| EE02 | 0.0000 | 2.0000 | 11.0000 | −2.0000 | 9.0000 | 2.0000 | SATURATION |
| EE03 | +3.0000 | 4.1270 | 10.8730 | −1.1270 | 6.7460 | 2.8730 | SATURATION |
| EE04 | +1.0000 | 0.0000 | 8.7500 | +1.0000 | 8.7500 | 5.0000 | SATURATION |
| EE05 | 0.0000 | 1.5279 | 11.9443 | −1.5279 | 10.4164 | 2.4721 | SATURATION |
| EE06 | +3.0000 | 2.2532 | 9.3670 | +0.7468 | 7.1138 | 4.7468 | SATURATION |
| EE07 | +4.0000 | 0.0000 | 7.0000 | +4.0000 | 7.0000 | 2.0000 | SATURATION |
| EE08 | +5.0000 | 1.0000 | 11.0000 | +4.0000 | 10.0000 | 2.0000 | SATURATION |
| EE09 | +4.0000 | 0.0000 | 4.0000 | +4.0000 | 4.0000 | 2.0000 | SATURATION |

---

## 3. Equation consistency — ตัวอย่างการคำนวณมืออย่างน้อย 3 ตัวอย่าง ครบทั้ง 3 ตระกูล

### 3.1 JFET self-bias — EE02

V<sub>GS</sub> = −I<sub>D</sub>R<sub>S</sub> (V<sub>G</sub> = 0) และ Shockley I<sub>D</sub> = I<sub>DSS</sub>(1 − V<sub>GS</sub>/V<sub>P</sub>)²
ให้ x = I<sub>D</sub> (mA), R<sub>S</sub> = 1 kΩ → V<sub>GS</sub> = −x (V)

```
x = 8 (1 − (−x)/(−4))² = 8 (1 − 0.25x)² = 8 − 4x + 0.5x²
0.5x² − 5x + 8 = 0  →  x² − 10x + 16 = 0  →  x = 2 หรือ x = 8
x = 8 mA → VGS = −8 V < VP = −4 V  (นอกขอบเขต ทิ้ง)
x = 2 mA → VGS = −2 V  ✓
VS = 2 mA × 1 kΩ = 2 V ,  VD = 15 − 2 mA × 2 kΩ = 11 V ,  VDS = 11 − 2 = 9 V
VDS ≥ VGS − VP = −2 − (−4) = 2 V  →  SATURATION
```

### 3.2 JFET voltage-divider — EE03 (แสดงการเลือกรากทางกายภาพ)

```
VG  = VDD·R2/(R1 + R2) = 15 × 100/(400 + 100) = 3 V
VGS = 3 − x·1 kΩ = 3 − x  (x = ID ใน mA)
x   = 8 (1 − (3 − x)/(−4))² = 0.5 (7 − x)² = 24.5 − 7x + 0.5x²
x² − 16x + 49 = 0  →  x = 8 ± √15 = 4.12702 หรือ 11.87298
```

| ราก | V<sub>GS</sub> = 3 − x | ตรวจ V<sub>P</sub> ≤ V<sub>GS</sub> ≤ 0 | สรุป |
|---|---|---|---|
| x = 11.873 mA | **−8.873 V** | −8.873 < −4 ❌ | รากนอกขอบเขต — โปรแกรมรายงานว่า rejected |
| x = 4.127 mA | **−1.127 V** | −4 ≤ −1.127 ≤ 0 ✅ | รากที่ถูกต้อง |

```
VS = 4.12702 V ,  VD = 15 − 4.12702 = 10.87298 V ,  VDS = 6.74597 V
VDS(sat,min) = VGS − VP = −1.12702 + 4 = 2.87298 V ;  6.746 ≥ 2.873 → SATURATION
```

> จุดที่พลาดง่ายคือเอา V<sub>G</sub> = 3 V ไปแทน V<sub>GS</sub> ตรง ๆ — โปรแกรมแยกให้เห็นในหน้าเว็บว่า
> "VG = 3 V comes from the divider, but the transistor sees VGSQ = −1.127 V because VS = 4.127 V"
> และตาราง root แสดงทั้งรากที่รับและรากที่ทิ้งพร้อมเหตุผล (ER-06)

### 3.3 d-MOSFET fixed bias ที่ V<sub>GS</sub> > 0 — EE04

```
VGS = VGG = +1 V   (RS = 0, source grounded)
ID  = 8 (1 − (+1)/(−4))² = 8 × (1.25)² = 8 × 1.5625 = 12.5 mA   (> IDSS ได้เพราะ VGS > 0)
VD  = 15 − 12.5 mA × 0.5 kΩ = 15 − 6.25 = 8.75 V ,  VS = 0 V ,  VDS = 8.75 V
VDS ≥ VGS − VP = 1 − (−4) = 5 V  →  SATURATION
```

### 3.4 d-MOSFET voltage-divider — EE06

```
VG = 15 × 100/500 = 3 V ;  VGS = 3 − 0.2x  (RS = 0.2 kΩ, x = ID mA)
x  = 8 (1 − (3 − 0.2x)/(−4))² = 0.5 (7 − 0.2x)² = 24.5 − 1.4x + 0.02x²
0.02x² − 2.4x + 24.5 = 0 → x² − 120x + 1225 = 0 → x = 60 ± 5√95 = 11.2660 หรือ 108.734
รากที่สอง: VGS = 3 − 0.2(108.734) = −18.747 V < −4 V → ทิ้ง
รากที่รับ: IDQ = 11.2660 mA ,  VGSQ = 3 − 2.2532 = +0.7468 V ✓ (d-MOSFET รับ VGS บวกได้)
VS = 2.2532 V ,  VD = 15 − 11.2660×0.5 = 9.3670 V ,  VDS = 7.1138 V
VDS ≥ VGS − VP = 0.7468 + 4 = 4.7468 V → SATURATION
```

### 3.5 e-MOSFET voltage-divider — EE08

```
VG = 15 × 100/(200 + 100) = 5 V ;  VGS = 5 − 0.5x
x  = K (VGS − VT)² = 0.5 (3 − 0.5x)² ;  ให้ y = 3 − 0.5x → x = 0.5y² , y = 3 − 0.25y²
0.25y² + y − 3 = 0 → y² + 4y − 12 = 0 → y = 2 หรือ y = −6
y = 2  → IDQ = 2.0 mA ,  VGSQ = 5 − 1.0 = 4.0 V ✓
y = −6 → IDQ = 18 mA ,  VGSQ = 5 − 9 = −4 V < VT = 2 V → ทิ้ง (cutoff branch)
VS = 1.0 V ,  VD = 15 − 4 = 11.0 V ,  VDS = 10.0 V ≥ VGS − VT = 2 V → SATURATION
```

### 3.6 e-MOSFET drain-to-gate feedback — EE09

```
IG = 0 → VG = VD → VGS = VDD − ID·RD = 12 − 2x   (x = ID mA, RD = 2 kΩ)
x = 1 × (VGS − VT)² = (12 − 2x − 2)² = (10 − 2x)²
ให้ y = 10 − 2x → x = y² , y = 10 − 2y² → 2y² + y − 10 = 0 → y = 2 หรือ y = −2.5
y = 2   → IDQ = 4 mA ,  VGSQ = 12 − 8 = 4 V ✓ (= VT + y)
y = −2.5 → IDQ = 6.25 mA , VGSQ = 2 − 2.5 = −0.5 V < VT → ทิ้ง
VDSQ = VD − VS = 4 − 0 = 4 V = VGSQ (โดยโครงสร้าง) ≥ VGS − VT = 2 V → SATURATION
```

### 3.7 เคสอื่น ๆ (ตรวจย้อนหลังได้จาก `py run.py ee`)

- **EE01** JFET fixed: V<sub>GS</sub> = −2 V → I<sub>D</sub> = 8(1 − 0.5)² = 2 mA, V<sub>D</sub> = 15 − 4 = 11 V, V<sub>DS</sub> = 11 ≥ 2 ✓
- **EE05** d-MOS self (R<sub>S</sub> 0.5 kΩ): x = 8(1 − x/8)² → u = x/8, u = (1 − u)² → u = (3 ± √5)/2 → x = 3.0557 mA, V<sub>GS</sub> = −1.5279 V, V<sub>DS</sub> = 10.4164 V ✓ (root u = 2.618 → V<sub>GS</sub> = −10.47 V ทิ้ง)
- **EE07** e-MOS fixed: V<sub>GS</sub> = +4 V → I<sub>D</sub> = 1 mA/V² × (4 − 2)² = 4 mA, V<sub>D</sub> = 7 V, V<sub>DS</sub> = 7 ≥ 2 ✓

---

## 4. Engineering graphs (ER-04)

ทุกหน้าเว็บและไฟล์ PNG ใช้ `QPoint` ตัวเดียวกันทั้งการ์ดตัวเลขและกราฟ (ER-03) กราฟมี 2 แผงตามใบงาน:

| แผง | แกน | เส้นที่วาด | จุด Q |
|---|---|---|---|
| **A** Transfer characteristic × bias line | V<sub>GS</sub> (V) – I<sub>D</sub> (mA) | เส้นอุปกรณ์ (Shockley / threshold law) + เส้นไบแอสของวงจร (ทึบ) + เส้น V<sub>P</sub>/V<sub>T</sub> | (V<sub>GSQ</sub>, I<sub>DQ</sub>) คำนวณจริงจาก solver |
| **B** DC drain load line | V<sub>DS</sub> (V) – I<sub>D</sub> (mA) | V<sub>DS</sub> = V<sub>DD</sub> − I<sub>D</sub>(R<sub>D</sub> + R<sub>S</sub>) + เส้นขอบ Saturation V<sub>DS</sub> = V<sub>GS</sub> − V<sub>P</sub> (หรือ − V<sub>T</sub>) + แรเงา Ohmic | (V<sub>DSQ</sub>, I<sub>DQ</sub>) |

- **ไม่เอา Shockley curve ไปวาดทับ load line** เพราะเป็นคนละแกน — load line อยู่บนระนาบ V<sub>DS</sub>–I<sub>D</sub> เท่านั้น
- เส้นขอบ Saturation คำนวณจากสมการอุปกรณ์จริง ไม่ได้วาดมือ
- ไฟล์หลักฐาน: `outputs/lab06/ee01.png`–`ee09.png`, `outputs/lab06/x1.png`–`x5.png` (limit cases), `outputs/lab06/sweep_ee02_rs.png`
- ภาพหน้าเว็บจริง: `docs/screenshots/web_ee02_self_jfet.jpeg`, `web_ee03_divider_jfet.jpeg`, `web_ee04_fixed_dmos.jpeg`, `web_ee09_feedback_emos.jpeg`

---

## 5. Model validity — ER-02 (ไม่ยืนยัน Q-point เมื่อแบบจำลองไม่ครอบคลุม)

| Case | สถานการณ์ | Expected | Observed (โปรแกรม) | ผล |
|---|---|---|---|---|
| **X1** | EE02 ลด V<sub>DD</sub> เหลือ 6 V | OHMIC: V<sub>DSQ</sub> 0 V < V<sub>DS(sat)</sub> 2 V → model ไม่ใช้ + W3 | `OHMIC, VDSQ = 0.0000 V, warnings = 1` (W3) — badge `REGION_FAIL` | **PASS** |
| **X2** | e-MOSFET fixed V<sub>G</sub> = 1.5 V < V<sub>T</sub> = 2 V | CUTOFF, I<sub>DQ</sub> = 0 A (ไม่ใช้สมการกำลังสอง) | `CUTOFF, IDQ = 0.0000 mA` — badge `CUTOFF` | **PASS** |
| **X3** | JFET fixed V<sub>GG</sub> = +2 V | INPUT INVALID + W7 (V<sub>GS</sub> > 0 forward bias) | `INPUT INVALID, warnings = 1` (W7) — ไม่คำนวณ Q-point | **PASS** |
| **X4** | EE03 แยกรากทั้งสอง | รับ V<sub>GSQ</sub> = −1.127 V, ทิ้ง −8.873 V พร้อมเหตุผล | `accepted −1.1270 V, rejected −8.8730 V (outside the model window)` | **PASS** |
| **X5** | V<sub>GG</sub> = 0, R<sub>S</sub> = 0 (ไม่มีไบแอส) | I<sub>DQ</sub> = I<sub>DSS</sub> = 8 mA + W1 | `IDQ = 8.0000 mA, warnings = 3` (W1 + W2 + W3) | **PASS** |

**Warning codes ที่ใช้:**

| Code | ความหมาย |
|---|---|
| W1 | V<sub>GG</sub> = 0 และ R<sub>S</sub> = 0 → ไม่มีไบแอสเลย |
| W2 | R<sub>S</sub> = 0 (fixed bias) → ไม่มี source feedback, Q-point ไวต่อ device spread |
| W3 | V<sub>DS</sub> < V<sub>GS</sub> − V<sub>P</sub> (หรือ − V<sub>T</sub>) → Ohmic, model ไม่ใช้ |
| W4 | V<sub>DS</sub> อยู่ในระยะ 0.5 V จากขอบ Saturation |
| W5 | V<sub>DS</sub> ≤ 0 V |
| W6 | V<sub>GS</sub> อยู่ในระยะ 0.1 V จาก V<sub>P</sub>/V<sub>T</sub> (ใกล้ cutoff) |
| W7 | JFET ถูกไบแอสให้ V<sub>GS</sub> > 0 V → input invalid |
| W8 | d-MOSFET V<sub>GSQ</sub> > 0.5 V → gate junction forward bias, IG ≠ 0 (โมเดล ideal) |
| W9 | e-MOSFET self-bias (ไม่ใช่วงจรมาตรฐาน) |
| W10 | V<sub>DSQ</sub> < 0 → no physical root |

---

## 6. Parameter study — sweep แล้ว Q-point ขยับจริง

หน้าเว็บมีส่วน **"6 · Parameter study"** เลือกพารามิเตอร์แล้วกด **Re-analyze ±20 %** ระบบ re-solve 5 ค่า (base × 0.8, 0.9, 1.0, 1.1, 1.2) ด้วยสมการชุดเดิม แล้วแสดงตาราง + กราฟ

**EE02 — sweep R<sub>S</sub> (ค่าเริ่มต้นของ self-bias):**

| R<sub>S</sub> (kΩ) | I<sub>DQ</sub> (mA) | V<sub>GSQ</sub> (V) | V<sub>DSQ</sub> (V) | สถานะ |
|---|---|---|---|---|
| 0.8 | 2.3117 | −1.849 | 8.526 | MODEL_VALID |
| 0.9 | 2.1436 | −1.929 | 8.783 | MODEL_VALID |
| 1.0 | 2.0000 | −2.000 | 9.000 | MODEL_VALID |
| 1.1 | 1.8761 | −2.063 | 9.186 | MODEL_VALID |
| 1.2 | 1.7666 | −2.120 | 9.346 | MODEL_VALID |

→ R<sub>S</sub> เพิ่มขึ้น → feedback แรงขึ้น → I<sub>DQ</sub> ลดลง, V<sub>GSQ</sub> ใกล้ V<sub>P</sub> มากขึ้น, V<sub>DSQ</sub> สูงขึ้น (สอดคล้องกับ `sweep_ee02_rs.png`: 0.5 kΩ → 3.0557 mA … 1.5 kΩ → 1.5086 mA)

**EE03 — sweep V<sub>DD</sub>** (divider: V<sub>G</sub> ขยับตาม V<sub>DD</sub>):

| V<sub>DD</sub> (V) | I<sub>DQ</sub> (mA) | V<sub>GSQ</sub> (V) | V<sub>DSQ</sub> (V) |
|---|---|---|---|
| 12 | 3.685 | −1.285 | 4.630 |
| 13.5 | 3.905 | −1.205 | 5.689 |
| 15 | 4.127 | −1.127 | 6.746 |
| 16.5 | 4.350 | −1.050 | 7.799 |
| 18 | 4.575 | −0.975 | 8.850 |

**EE04 — sweep V<sub>GG</sub>** (d-MOSFET fixed, V<sub>GS</sub> > 0): 0.8 V → 11.52 mA · 1.0 V → 12.50 mA · 1.2 V → 13.52 mA (I<sub>D</sub> = 8(1 − V<sub>GG</sub>/(−4))² ตรงตามมือ)

**EE09 — sweep V<sub>DD</sub>** (e-MOSFET feedback): 9.6 V → 2.942 mA (V<sub>GSQ</sub> = V<sub>DSQ</sub> = 3.715 V) · 12 V → 4.000 mA (4.000 V) · 14.4 V → 5.074 mA (4.252 V)

**RG ไม่มีผลต่อ DC:** ทดสอบใน `tests/test_fet.py::SweepTests::test_rg_has_no_dc_effect` — R<sub>G</sub> = 1 kΩ กับ 100 MΩ ให้ I<sub>DQ</sub>, V<sub>GSQ</sub>, V<sub>DSQ</sub> ตรงกันถึง 1e-12 เพราะ I<sub>G</sub> = 0 → V<sub>RG</sub> = 0 (แสดงข้อความนี้ในหน้าเว็บทุกจุดที่เกี่ยวข้อง)

**ข้อกำหนด "ปรับอย่างน้อย 1 ค่าได้โดยไม่ต้องสร้างเคสใหม่":** หน้าเว็บแก้ช่องไหนก็ได้ (VDD, RD, RS, R1, R2, RG, VGG, IDSS, VP, VT, K) พร้อมหน่วยแยกทุกช่อง แล้วกด **Analyze Q-point** — ไม่ต้อง reload หรือสร้างเคสใหม่

---

## 7. หลักฐานหน้าเว็บ (Web UI = สิ่งที่ส่งใน Lab 06)

```powershell
py run.py fetweb --port 8001
```

| หลักฐาน | ภาพ/ไฟล์ | สิ่งที่เห็น |
|---|---|---|
| EE02 (JFET self-bias) หน้าเริ่มต้น | `docs/screenshots/web_ee02_self_jfet.jpeg` | กราฟ 2 แผง, Q-point (2 mA, −2 V, 9 V), สถานะ MODEL_VALID, root table (รับ −2 V / ทิ้ง −8 V), sweep R<sub>S</sub>, schematic JFET |
| EE03 (JFET divider) | `docs/screenshots/web_ee03_divider_jfet.jpeg` | VG = 3 V แต่ VGSQ = −1.127 V, root ที่ถูกปัดตก −8.873 V, node voltages ครบ |
| EE04 (d-MOSFET fixed V<sub>GS</sub> > 0) | `docs/screenshots/web_ee04_fixed_dmos.jpeg` | VGSQ = +1 V, IDQ = 12.5 mA, W2 + W8, schematic d-MOSFET |
| EE09 (e-MOSFET feedback) | `docs/screenshots/web_ee09_feedback_emos.jpeg` | VGSQ = VDSQ = 4 V, root ที่ถูกปัดตก −0.5 V, schematic แบบ gate tied to drain |
| Region fail (X1) | `docs/screenshots/web_ohmic_vdd6.jpeg` | badge `REGION_FAIL`, W3, verdict "cannot confirm a Q-point", sweep แสดง NO_ROOT/REGION_FAIL |
| Cutoff (X2) | `docs/screenshots/web_cutoff_emos.jpeg` | badge `CUTOFF`, IDQ = 0 mA, กราฟไม่มีจุด Q |
| Input invalid (X3) | `docs/screenshots/web_invalid_jfet.jpeg` | badge `INPUT_INVALID`, W7, ไม่มีจุด Q บนกราฟ, step box แจ้งว่าไม่คำนวณ Q-point |

**Schematic (SVG inline):** 12 แบบ (3 ตระกูล × 4 วิธี) สัญลักษณ์ต่างกัน:
JFET = แท่ง channel ต่อเนื่อง + ลูกศรเกตเข้าหา channel · d-MOSFET = channel ต่อเนื่อง + เกตหุ้มฉนวน + ลูกศร substrate · e-MOSFET = channel ขาด 3 ท่อน
วงจรไบแอสตรงตามวิธี: fixed = V<sub>GG</sub> + source ลงกราวด์ · self = R<sub>G</sub> ลงกราวด์ + R<sub>S</sub> · divider = R1/R2 + R<sub>S</sub> · feedback = R<sub>G</sub> จาก gate ไป drain + R<sub>S</sub> = 0

---

## 8. ER-01 … ER-06 mapping

| ER | ข้อกำหนด | หลักฐาน |
|---|---|---|
| ER-01 | เอาต์พุตตามอินพุตปัจจุบัน | ฟอร์มเดียว POST `/solve` → `_parse()` → `solve_q()` ใหม่ทุกครั้ง (ไม่ cache); เปลี่ยน unit ได้ทุกช่อง |
| ER-02 | ไม่ยืนยัน Q-point เมื่อ model ไม่ครอบคลุม | X1–X5 + badge `REGION_FAIL` / `CUTOFF` / `INPUT_INVALID` / `NO_ROOT`; `model_applicable` เป็น False; verdict อธิบายเหตุผล |
| ER-03 | หน่วย + จุดอ้างอิงแรงดัน, ตัวเลข/กราฟ/สถานะมาจากอินพุตชุดเดียวกัน | ทุกช่องมีหน่วยแยก, ทุกค่ามีหน่วยในตาราง "All voltages measured from ground (0 V)"; กราฟและตารางสร้างจาก `QPoint` เดียวกัน |
| ER-04 | จุด Q บนกราฟมาจากการคำนวณจริง | `save_qpoint_plot(point=...)` plot ที่ `(point.vgsq, point.idq)` และ `(point.vdsq, point.idq)`; มี residual ยืนยัน (< 1e-12) |
| ER-05 | UI ช่วยให้เข้าใจ ไม่ตัดสินจากความสวยหรือเฟรมเวิร์ก | หน้าเดียว: schematic + สมการ + แทนค่า + root table + กราฟ 2 แผง + คำอธิบาย verdict + warning + sweep; เป็น HTML ล้วนไม่ต้อง JS |
| ER-06 | ให้เหตุผลเชิงวิศวกรรม | verdict บอกเงื่อนไข V<sub>DS</sub> ≥ V<sub>GS</sub> − V<sub>P</sub>; root table บอกเหตุผลที่ reject; hint อธิบาย R<sub>G</sub> ไม่มีผล DC; W-codes อธิบายสาเหตุ |

---

## 9. ปัญหาที่พบระหว่างพัฒนา (และวิธีแก้)

| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| EE03 (divider) ถูกตัดสินเป็น INPUT INVALID | โค้ดเดิมเช็ค V<sub>G</sub> (open-circuit) > 0 แทน V<sub>GSQ</sub> ที่แก้ได้ — divider ให้ V<sub>G</sub> = +3 V ได้แต่ V<sub>GSQ</sub> = −1.13 V ถูกต้อง | เปลี่ยน solver เป็น bisection บน V<sub>GS</sub> ในช่วง gate window ของอุปกรณ์: g(V<sub>GS</sub>) = V<sub>GS</sub> + B·I<sub>D</sub>(V<sub>GS</sub>) − A เป็นฟังก์ชันเพิ่มอย่างเดียว → มีรากเดียวในช่วงที่ถูกต้อง |
| หลังสลับ bisection แล้ว EE02 ได้ IDQ = 4 mA, V<sub>GS</sub> = −4 V | `_bisect` เขียนสำหรับฟังก์ชันลดลง (อัปเดต low/high กลับด้าน) | แก้ให้เป็น convention ฟังก์ชันเพิ่ม: `f(mid) > 0 → high = mid`, `else → low = mid` |
| กราฟแผง A ยืดแกน V<sub>GS</sub> ไปถึง 3 V (divider) | ใช้ `point.a` เป็นขอบแกน | ใช้ขอบจาก gate window ของอุปกรณ์ (`lo_a`, `hi_a`) แล้วขยายตาม V<sub>GSQ</sub> |
| กราฟแผง A ไม่มีจุด Q / แกน Y ผิดหน่วย | `id_top` ถูกเก็บเป็น A แต่แกนเป็น mA | คูณ 1e3 (`id_top = max(id_from_device [mA]) × 1.08`) |
| label "JFET/d-MOSFET/e-MOSFET" ทับ R<sub>S</sub> | วาง label ใต้ตัวอุปกรณ์ | ย้าย label ไปทางขวาบน `(cx + 16, cy − 8)` |
| แบตเตอรี่ V<sub>GG</sub> ทับสัญลักษณ์ MOSFET | จุดต่อเกตถูกคำนวณจาก `rail_left` ซึ่งเป็น cx | ตรึง x ของข่ายเกต (`gx = 126`) และวาด source ลงกราวด์ไม่มี R<sub>S</sub> สำหรับ fixed/feedback |
| ช่อง R<sub>S</sub> ยังโผล่ในโหมด fixed/feedback | `visible_fields()` ใส่ rs ใน fixed | ตัด rs ออกจาก fixed/feedback และบังคับ rs = 0 ใน `_parse()` (กรอกมาจะถูกละเลยตาม handout) |
| step box ของ invalid case แสดงการแทนค่าที่ไร้สาระ | `steps()` ไม่มี branch สำหรับ INVALID | เพิ่ม branch แจ้งว่าข่ายไบแอสขอ V<sub>GS</sub> นอกช่วงโมเดล จึงไม่คำนวณ Q-point |
| server log มี ConnectionResetError ตอนปิดแท็บ | `http.server` ไม่ดัก exception จาก keep-alive | override `Handler.handle()` ดัก `ConnectionResetError / ConnectionAbortedError / BrokenPipeError` |

---

## 10. ข้อจำกัด

- เป็นการตรวจกับ **แบบจำลอง** ไม่ได้วัดกับอุปกรณ์จริง — ยืนยันความถูกต้องของสมการ/การแก้สมการ ไม่ได้ยืนยันค่า I<sub>DSS</sub>, V<sub>P</sub>, V<sub>T</sub>, K ของอุปกรณ์จริง
- โมเดลไม่รวม channel-length modulation, gate leakage, breakdown, capacitance, อุณหภูมิ
- d-MOSFET ที่ V<sub>GS</sub> > 0.5 V (เช่น EE04, EE06) แบบจริงจะมี gate junction forward bias ทำให้ I<sub>G</sub> ≠ 0 — โปรแกรมเตือนด้วย W8 แต่ยังใช้สมการ ideal ตาม handout
- e-MOSFET self-bias มีในตัวเลือกแต่ไม่ typical (เตือน W9) และได้ cutoff เสมอถ้า V<sub>G</sub> = 0
- สมการ e-MOSFET ใช้ K ที่ผู้ใช้กรอก (mA/V² หรือ A/V²) — ถ้าใช้ค่า K ในรูปแบบอื่น (เช่น µA/V²) ต้องแปลงหน่วยก่อน
- แกน D ยังไม่รวม R1/R2 sweep (sweep ทำได้กับ VDD, RD, RS, VGG, IDSS, VP, VT, K)
