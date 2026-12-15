# Lab 05 — validation.md

> **โปรเจกต์:** Projectlab5 — JFET Analyzer
> **วันที่ทดสอบ:** 15 ธันวาคม 2026
> **สภาพแวดล้อม:** Windows, Python 3.14.2, matplotlib 3.11.2 (headless `Agg`)
> **หลักการ:** ทุกเคสต้องมี **Expected จากการคำนวณมือ** ก่อน แล้วจึงเทียบกับ **Observed จากโปรแกรม**
> ไม่มีเคสใดที่เอา output ของโปรแกรมมาเป็นคำตอบเอง

---

## 1. วิธีรันซ้ำ

```powershell
py run.py                          # เคสเริ่มต้น = J4 (self-bias, VDD = 15 V)
py run.py selftest                 # รัน J1–J7 ทั้งหมดและสรุป PASS/FAIL
py -m unittest discover -s tests   # automated tests 15 เคส
```

ผลรันล่าสุด: **`7/7 cases PASS`** และ **`Ran 15 tests ... OK`**

---

## 2. สรุปผลทดสอบ J1–J7

| Case | Input | Expected (คำนวณมือ) | Observed (โปรแกรม) | ผล |
|---|---|---|---|---|
| **J1** | I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V, V<sub>GS</sub> = 0 V | I<sub>D</sub> = 8 mA | `ID = 8.000000 mA` | **PASS** |
| **J2** | I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V, V<sub>GS</sub> = V<sub>P</sub> = −4 V | I<sub>D</sub> = 0 A (Cutoff) | `ID = 0.000000 nA` | **PASS** |
| **J3** | I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V, V<sub>GS</sub> = −2 V | I<sub>D</sub> = 2 mA | `ID = 2.000000 mA` | **PASS** |
| **J4** | V<sub>DD</sub> = 15 V, R<sub>D</sub> = 2 kΩ, R<sub>S</sub> = 1 kΩ, I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V | I<sub>DQ</sub> = 2 mA, V<sub>GSQ</sub> = −2 V, V<sub>DSQ</sub> = 9 V, V<sub>DS(sat)</sub> = 2 V, **Saturation** | `IDQ = 2.000000 mA, VGSQ = -2.0000 V, VDSQ = 9.0000 V, VDS(sat) = 2.0000 V, SATURATION` | **PASS** |
| **J5** | V<sub>DD</sub> = 6 V (อื่น ๆ เท่า J4) | I<sub>DQ</sub> = 2 mA, V<sub>DSQ</sub> = 0 V < 2 V → **Ohmic + Warning** | `IDQ = 2.000000 mA, VDSQ = 0.0000 V, OHMIC, warnings = 1` | **PASS** |
| **J6** | V<sub>P</sub> = +2 V และ V<sub>GS</sub> = +1 V | ต้องถูกปฏิเสธทั้งคู่ (Validation/Error) | `2/2 inputs rejected with ModelError`, exit code 2 | **PASS** |
| **J7** | V<sub>DD</sub> = 16 V, R<sub>D</sub> = 2 kΩ, R<sub>S</sub> = 0, V<sub>GG</sub> = 2 V, I<sub>DSS</sub> = 10 mA, V<sub>P</sub> = −8 V | I<sub>DQ</sub> = 5.625 mA, V<sub>GSQ</sub> = −2 V, V<sub>DSQ</sub> = 4.75 V < 6 V → **Ohmic + Warning** | `IDQ = 5.625000 mA, VGSQ = -2.0000 V, VDSQ = 4.7500 V, VDS(sat) = 6.0000 V, OHMIC, warnings = 2` | **PASS** |

> J7 คือโจทย์วงจร Fixed Gate Bias (แบตเตอรี่ 2 V, ไม่มี R<sub>S</sub>) ที่ใช้เป็นกรณีศึกษาเพิ่มจากใบงาน

---

## 3. การคำนวณมือ (Transfer) — J3

ให้ I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V, V<sub>GS</sub> = −2 V

```
ID = IDSS (1 − VGS/VP)²
   = 8 mA × (1 − (−2)/(−4))²
   = 8 mA × (1 − 0.5)²
   = 8 mA × 0.25
   = 2 mA
```

ตรวจเงื่อนไข: V<sub>P</sub> ≤ V<sub>GS</sub> ≤ 0 → −4 ≤ −2 ≤ 0 ✅ ใช้ Shockley ได้
โปรแกรมรายงาน `ID = 2.000000 mA` ตรงกับมือ (คลาดเคลื่อน < 1e-6 แบบ relative)

---

## 4. การคำนวณมือ (Self-Bias) — J4 และเหตุผลการเลือกราก

วงจร Self-Bias: V<sub>G</sub> = 0, V<sub>S</sub> = I<sub>D</sub>R<sub>S</sub> → **V<sub>GS</sub> = −I<sub>D</sub>R<sub>S</sub>**
แทนใน Shockley (ให้ x = I<sub>D</sub> หน่วย mA, R<sub>S</sub> = 1 kΩ → V<sub>GS</sub> = −x V)

```
x = 8 (1 − (−x)/(−4))²
x = 8 (1 − 0.25x)²
x = 8 (1 − 0.5x + 0.0625x²)
x = 8 − 4x + 0.5x²
0.5x² − 5x + 8 = 0
x² − 10x + 16 = 0
x = (10 ± √(100 − 64)) / 2 = (10 ± 6) / 2
x = 8  หรือ  x = 2      (mA)
```

**การเลือกราก:**

| ราก | V<sub>GS</sub> = −I<sub>D</sub>R<sub>S</sub> | ตรวจ V<sub>P</sub> ≤ V<sub>GS</sub> ≤ 0 | สรุป |
|---|---|---|---|
| I<sub>D</sub> = 8 mA | V<sub>GS</sub> = −8 V | −8 V < V<sub>P</sub> = −4 V ❌ (อุปกรณ์ cutoff แล้ว) | **รากนอกขอบเขต — ทิ้ง** |
| I<sub>D</sub> = 2 mA | V<sub>GS</sub> = −2 V | −4 ≤ −2 ≤ 0 ✅ | **รากที่ถูกต้อง** |

```
IDQ  = 2 mA
VGSQ = −2 V
VS   = IDQ·RS = 2 mA × 1 kΩ = 2 V
VD   = VDD − IDQ·RD = 15 − (2 mA × 2 kΩ) = 15 − 4 = 11 V
VDSQ = VD − VS = 11 − 2 = 9 V        (หรือ 15 − 2 mA × 3 kΩ = 9 V)
VDS(sat,min) = VGSQ − VP = −2 − (−4) = 2 V
ตรวจย่าน: VDSQ = 9 V ≥ 2 V → SATURATION ✅
```

โปรแกรมเลือก **I<sub>DQ</sub> = 2 mA** เองโดยไม่ต้องเดาราก เพราะแก้ด้วย Bisection บนช่วง [0, I<sub>DSS</sub>]
ที่พิสูจน์แล้วว่ามีรากเดียว (ฟังก์ชันลดลงอย่างเดียว) แล้วยังถูกตรวจซ้ำด้วย residual ว่าเป็นรากจริง

---

## 5. กรณีที่โมเดลใช้ไม่ได้ — J5 และ J7

### J5: ลดไฟเลี้ยงเหลือ V<sub>DD</sub> = 6 V

วงจรไบแอสเดิมให้ I<sub>DQ</sub> = 2 mA เท่าเดิม แต่

```
VDSQ = VDD − IDQ(RD + RS) = 6 − 2 mA × 3 kΩ = 6 − 6 = 0 V
VDS(sat,min) = 2 V  →  0 V < 2 V
```

→ โปรแกรมรายงาน `Region: OHMIC / TRIODE`, `Verdict: Shockley model NOT APPLICABLE`
และออกคำเตือน `W3` — ไม่รายงานเป็น Q-point ที่เชื่อถือได้

### J7: Fixed Gate Bias (โจทย์จากภาพ)

```
VGS = −VGG = −2 V         (RS = 0 → ไม่มีแรงดันตกคร่อม RS)
ID  = 10 (1 − (−2)/(−8))² = 10 (0.75)² = 5.625 mA
VD  = 16 − 5.625 mA × 2 kΩ = 16 − 11.25 = 4.75 V ,  VS = 0 V
VDS = 4.75 V ,  VDS(sat,min) = −2 − (−8) = 6 V
4.75 V < 6 V → OHMIC
```

→ ได้คำเตือน `W2` (RS = 0, ไม่มี self-bias) และ `W3` (V<sub>DS</sub> ต่ำกว่าเกณฑ์ Saturation)
ถ้าใช้สมการ triode จริงกระแสจะอยู่ราว 5.5 mA ที่ V<sub>DS</sub> ≈ 5 V ไม่ใช่ 5.625 mA
จึงยืนยันว่า **ห้ามรายงาน 5.625 mA เป็น Q-point ที่ใช้ได้**

---

## 6. อินพุตผิดเงื่อนไข — J6

```text
> py run.py bias --vp 2
ERROR: VP must be < 0 V for an N-channel JFET (got 2 V); VP = 0 V divides by zero
       and VP > 0 V is outside the model
(exit code 2)

> py run.py transfer --vgs 1
ERROR: VGS = 1 V is > 0 V: forward gate bias is outside this lab's model
       (valid range VP <= VGS <= 0 V)
(exit code 2)
```

ทั้งสองกรณีไม่มี traceback และไม่คำนวณต่อ — ตรงตาม AC5

---

## 7. การตรวจสอบเพิ่มเติม

| รายการ | วิธีทดสอบ | ผล |
|---|---|---|
| หน่วยเข้า mV / Ω | `--vp -4000 --vp-unit mv --rd 2000 --rd-unit ohm --rs 1000 --rs-unit ohm` | VP = −4 V, R<sub>D</sub> = 2000 Ω, I<sub>DQ</sub> = 2 mA → ตรงกับ J4 |
| หน่วยแสดงผล mV / A | `--unit-current a --unit-voltage mv` | `VGSQ = -2000.0 mV`, `IDQ = 0.002000 A`, `VDSQ = 9000.0 mV` |
| หน่วยแสดงผล µA | `--unit-current ua` | `IDQ = 2000.0 uA` (เท่ากับ 2 mA) |
| Residual | ดู `outputs/report.txt` | r₁ = 0 A, r₂ = 0 V, bracket width ≈ 9.1e-16 A |
| ไฟล์ผลลัพธ์ | `py run.py` | ได้ `report.txt`, `transfer_curve.csv` (201 แถว), `transfer_curve.png` |
| Automated tests | `py -m unittest discover -s tests` | `Ran 15 tests ... OK` |
| เว็บ UI (ไม่บังคับ) | `py run.py web --port 8000` แล้ว POST `/solve` ด้วยค่าเริ่มต้น | HTTP 200 · SATURATION · I<sub>DQ</sub> = 2 mA · V<sub>DSQ</sub> = 9 V · กราฟฝังในหน้า |
| เว็บ UI เคสเตือน | POST ค่า V<sub>DD</sub> = 6 V | HTTP 200 · OHMIC · มี W3 |
| เว็บ UI เคสผิด | POST V<sub>P</sub> = +2 V | HTTP 400 · กล่องแจ้งข้อผิด · ไม่ crash |

---

## 8. ปัญหาที่พบระหว่างพัฒนา (และวิธีแก้)

| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| J5 ขึ้น FAIL ทั้งที่ค่าใกล้เคียง (`VDSQ = 1.36e-12 V` ไม่เท่ากับ 0) | เกณฑ์เทียบใช้ relative tolerance กับค่าคาดหวัง 0 ทำให้เศษปัดของ Bisection กลายเป็น error 100% | เพิ่ม absolute tolerance ใน `_close()` (1e-6 V สำหรับแรงดัน, 1e-9 A สำหรับกระแส) และปัด V<sub>DS</sub> ที่เล็กกว่า 1e-9 V ให้เป็น 0 V |
| เลขในกราฟขึ้น `1.363e-12 V` | ค่า V<sub>DS</sub> ที่ควรเป็นศูนย์พอดีเหลือเศษจากการลบ | การปัดด้านบนทำให้รายงานและกราฟขึ้น `0 V` |
| `--vgs` รับค่าบวกแล้วคำนวณต่อ | ยังไม่ตรวจขอบเขตก่อนเรียกโมเดล | เรียก `id_at()` เพื่อบังคับ `ModelError` ก่อนสร้างรายงาน |

---

## 9. ข้อจำกัดของการทดสอบนี้

- ทดสอบกับ **แบบจำลอง** ไม่ได้วัดกับ JFET จริง จึงยืนยันได้แค่ว่าโปรแกรมแก้สมการถูกต้อง
  ไม่ได้ยืนยันว่า I<sub>DSS</sub>/V<sub>P</sub> ของอุปกรณ์ตัวจริงตรงกับค่าที่กรอก
- ค่า I<sub>DSS</sub> และ V<sub>P</sub> ใช้ค่าเดียว ไม่ได้จำลองการกระจายระหว่างอุปกรณ์
- ยังไม่ทดสอบกรณี V<sub>GS</sub> ใกล้ 0 ที่สุด (forward bias เล็กน้อย) เพราะอยู่นอกขอบเขตแบบจำลอง
