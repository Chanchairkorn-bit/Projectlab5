# Lab 05 — Submission Checklist (Step 0–8)

> **ชื่อ-นามสกุล:** นาย ชาญไชยกรณ์ คานกลาง
> **รายวิชา:** ENG29 2121 Computer Programming for Electrical Engineers
> **งาน:** Individual Project — N-channel JFET Transfer + Self-Bias
> **วันที่:** 15/12/2026

---

## 1. ข้อมูลส่งงาน (Moodle)

```text
Repository : https://github.com/Chanchairkorn-bit/Projectlab5
Branch     : main
Commit SHA : ดึงค่าล่าสุดด้วย  git rev-parse HEAD   (หรือดูหน้า Commits บน GitHub)
```

> ใบงานกำหนดให้ส่ง **URL + SHA** ของ commit สุดท้าย — ใช้ค่าที่ได้จากคำสั่งข้างบน ณ ตอนส่ง

---

## 2. ตรวจตาม Step ของใบงาน

| Step | สิ่งที่ใบงานต้องการ | หลักฐานใน repo | สถานะ |
|---|---|---|---|
| 0 | repo ใหม่ + matplotlib พร้อม | repo `Projectlab5` แยกจาก BJT, `requirements.txt` (`matplotlib>=3.8`) | ✅ |
| 1 | `docs/ideas.md` ส่วน Before AI (คิดเองก่อน) | ผู้ใช้ 3 กลุ่ม, ปัญหา 4 ข้อ, input 6 ตัวพร้อมหน่วย, output 4 กลุ่ม, ข้อจำกัด 5 ข้อ | ✅ |
| 2 | AI Review ≥ 2 ข้อ + เหตุผลยอมรับ/ปฏิเสธ | R1–R14 พร้อมช่องการตัดสินใจที่ระบุเหตุผลทุกข้อ | ✅ |
| 3 | `docs/design.md`: Problem, FR ≥ 3, NFR ≥ 2, AC ≥ 4, Out-of-Scope, I/O Contract | FR 12 ข้อ, NFR 7 ข้อ, AC 8 ข้อ, Out-of-Scope 7 ข้อ, I/O Contract พร้อมหน่วย | ✅ |
| 4 | Architecture / Data Flow + "Design reviewed and approved by me" | §7 diagram + ตารางโมดูล, §11 ลงชื่อ นาย ชาญไชยกรณ์ คานกลาง 15/12/2026 | ✅ |
| 5 | Transfer Model + กราฟ I<sub>D</sub>(mA) vs V<sub>GS</sub>(V) | `src/jfet_model.py`, `outputs/transfer_curve.png` (แกนมีหน่วย V / mA) | ✅ |
| 6 | Self-Bias Solver + Q-point + Region check + Warning | `src/bias.py`, `outputs/report.txt` (Q-point + SATURATION), `--vdd 6` → OHMIC + W3 | ✅ |
| 7 | `docs/validation.md` ≥ 4 cases (Input → Expected → Observed → PASS/FAIL) | **7 cases (J1–J7)** + คำนวณมือ 2 กรณี + เหตุผลการเลือกราก | ✅ |
| 8 | README + Commit + Push + URL/SHA | README มีวิธีติดตั้ง/รัน/ตัวอย่างผล, push แล้วบน `origin/main` | ✅ |

---

## 3. Step 5 — Transfer Model (หลักฐานการรันจริง)

```powershell
py run.py transfer --vgs -2
```

```text
[2] TRANSFER CHECK at VGS = -2.000 V
  Shockley: ID = IDSS * (1 - VGS/VP)^2
          ID = 8 mA * (1 - (-2 V)/(-4 V))^2 = 2.000 mA

[3] TRANSFER TABLE
  201 points from VGS = -4.000 V (cutoff) to VGS = 0 V
  First: VGS = -4 V -> ID = 0.000 mA
  Last : VGS = 0 V -> ID = 8.000 mA
```

- กราฟ: `outputs/transfer_curve.png` — แกน X = V<sub>GS</sub> (V), แกน Y = I<sub>D</sub> (mA)
- มีเส้น Self-Bias, จุด Q พร้อมพิกัด (V, mA) และกล่องสรุปย่านการทำงาน
- ตารางข้อมูล: `outputs/transfer_curve.csv` (201 แถว: `vgs_v, id_a, id_ma`)

## 4. Step 6 — Self-Bias Solver, Q-point, Region, Warning

```powershell
py run.py
```

```text
  VGSQ = -2.000 V
  IDQ  = 2.000 mA
  VDSQ = 9.000 V
  VD   = 11.00 V
  VS   = 2.000 V
  VDS(sat,min) = VGSQ - VP = -2 V - (-4 V) = 2.000 V

  Region: SATURATION
  Check : VDS = 9 V >= VDS(sat,min) = 2 V -> PASS
  Verdict: Shockley model APPLICABLE for this Q-point.
```

กรณีไฟเลี้ยงต่ำ (ต้องมี Warning):

```powershell
py run.py bias --vdd 6
```

```text
  Region: OHMIC / TRIODE
  Check : VDS = 0 V < VDS(sat,min) = 2 V -> FAIL
  Verdict: Shockley model NOT APPLICABLE (ohmic/triode); do not trust IDQ.
  ! W3  VDS = 0 V < VDS(sat,min) = 2 V: ... NOT applicable ...
```

## 5. Step 7 — Verification (≥ 4 cases)

```powershell
py run.py selftest              # 7/7 cases PASS
py -m unittest discover -s tests  # 15 tests OK
```

| Case | Expected (มือ) | Observed (โปรแกรม) | ผล |
|---|---|---|---|
| J1 | 8 mA | 8.000000 mA | PASS |
| J2 | 0 A | 0 nA | PASS |
| J3 | 2 mA | 2.000000 mA | PASS |
| J4 | 2 mA / −2 V / 9 V / Saturation | ตรงทั้งหมด | PASS |
| J5 | V<sub>DS</sub> = 0 V → Ohmic | OHMIC + W3 | PASS |
| J6 | ปฏิเสธค่าผิด | ModelError ×2 (exit 2) | PASS |
| J7 | 5.625 mA แต่ V<sub>DS</sub> = 4.75 V < 6 V | OHMIC + W2, W3 | PASS |

## 6. Step 8 — Reproduce

```powershell
py -m pip install -r requirements.txt
py run.py selftest
py run.py
```

ผลลัพธ์จะถูกเขียนทับใน `outputs/` (report.txt, transfer_curve.csv, transfer_curve.png)

---

## 7. เว็บ UI (ไม่บังคับ)

Lab 05 ไม่ได้บังคับหน้าเว็บ — CLI คือสิ่งที่ใช้ให้คะแนน แต่มีหน้าเว็บ local ให้ดูผลแบบกราฟิก
โดยใช้ `http.server` ของ Python มาตรฐาน (ไม่เพิ่ม dependency, ไม่ใช้ Flask)

```powershell
py run.py web --port 8000     # เปิด http://127.0.0.1:8000/
```

ทดสอบแล้ว: ค่าเริ่มต้น → SATURATION / I<sub>DQ</sub> 2 mA / V<sub>DSQ</sub> 9 V ·
V<sub>DD</sub> = 6 V → OHMIC + W3 · V<sub>P</sub> = +2 V → HTTP 400 พร้อมข้อความ (ไม่ crash)

---

## 8. Rubric self-check

| เกณฑ์ | คะแนนเต็ม | หลักฐาน |
|---|---|---|
| ไอเดียก่อน AI + Scope/Requirements | 2 | `docs/ideas.md` |
| Architecture / Data Contract | 2 | `docs/design.md` §3–§7 + §11 |
| Python Transfer + Self-Bias ที่รันได้ | 3 | `src/jfet_model.py`, `src/bias.py`, `outputs/` |
| Engineering Verification | 2 | `docs/validation.md` (J1–J7 + มือ) |
| GitHub / README / รันซ้ำได้ | 1 | README + `selftest` 7/7 + unittest 15 OK |
