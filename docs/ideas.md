# Lab 05 — ideas.md

> ENG29 2121 · Individual JFET Project
> โปรเจกต์: Projectlab5 — JFET Analyzer (N-channel JFET, Shockley model + Self-Bias)

---

## Before AI (เขียนก่อนใช้ AI · 0–25 นาที)

### ผู้ใช้งาน

- วิศวกรทางไฟฟ้า
- ผู้สอน
- ผู้ตรวจสอบแล็ป

### ปัญหาที่ต้องการแก้

1. การอ่านกราฟที่ผิดพลาด และการคำนวณมือที่ผิดพลาด
2. ไม่รู้ว่าจุดการทำงานหลุดย่าน Saturation หรือไม่
3. สับสนเรื่องหน่วยและเครื่องหมาย
4. ขาดความโปร่งใสของแบบจำลอง (ไม่เห็นสมมติฐาน/ข้อจำกัด)

### Input ที่ต้องรับ

| พารามิเตอร์ | หน่วย | เงื่อนไข |
|---|---|---|
| I<sub>DSS</sub> | mA (ค่าเริ่มต้น), A, µA | > 0 |
| V<sub>DD</sub> | V | > 0 |
| R<sub>D</sub> | Ω, kΩ, MΩ | ≥ 0 |
| R<sub>S</sub> | Ω, kΩ, MΩ | ≥ 0 |
| V<sub>P</sub> | V, mV | < 0 |
| R<sub>G</sub> | Ω, kΩ, MΩ | ≥ 0 |

### Output ที่ต้องการให้แสดง

**1. จุดทำงานนิ่ง (Q-Point) พร้อมหน่วยชัดเจน**

- V<sub>GS</sub> (V, mV)
- I<sub>DQ</sub> (mA, A)
- V<sub>DSQ</sub> (V), V<sub>D</sub> (V), V<sub>S</sub> (V)

**2. ข้อมูลชุดกราฟ Transfer Characteristic + จุด Q-Point**

- ตารางชุดข้อมูล (V<sub>GS</sub>, I<sub>D</sub>) ช่วง V<sub>P</sub> ≤ V<sub>GS</sub> ≤ 0 V
- ตำแหน่งของ (V<sub>GSQ</sub>, I<sub>DQ</sub>) บนเส้นโค้ง
- เส้น Self-Bias Line (V<sub>GS</sub> = −I<sub>D</sub>R<sub>S</sub>) เพื่อแสดงจุดตัดเชิงกราฟ

**3. สถานะย่านการทำงานและการตรวจสอบความถูกต้อง (Verification & Region Status)**

- ค่าเกณฑ์ขั้นต่ำของย่าน Saturation: V<sub>DS(sat,min)</sub> = V<sub>GSQ</sub> − V<sub>P</sub> (V)
- สถานะว่าอยู่ในย่าน Saturation หรือไม่
- ค่า Residual จากการแทนกลับในสมการ Shockley และสมการ Self-Bias เพื่อยืนยันความแม่นยำเชิงตัวเลข

**4. รายการข้อจำกัดของแบบจำลองและคำเตือน (Model Limitations & Warnings)**

- แจ้งเตือนทันทีเมื่อค่าพารามิเตอร์ผิดเงื่อนไข
- แจ้งเตือนเมื่อจุดทำงานหลุดย่าน Saturation
- แจ้งเตือนเมื่อแรงดันตกคร่อมต่ำเกินไป

### ข้อจำกัด / สิ่งที่ต้องระวังทาง Engineering Electronics

1. **ย่านการทำงานไม่ตรงตามสมมติฐาน (Saturation vs. Ohmic/Cutoff)**
   สมการ Shockley I<sub>D</sub> = I<sub>DSS</sub>(1 − V<sub>GS</sub>/V<sub>P</sub>)² ใช้ได้เฉพาะย่าน
   Saturation (V<sub>DS</sub> ≥ V<sub>GS</sub> − V<sub>P</sub> และ I<sub>D</sub> > 0)
   หาก V<sub>DSQ</sub> < V<sub>GSQ</sub> − V<sub>P</sub> JFET จะเข้าสู่ย่าน Ohmic/Triode ซึ่งกระแสขึ้นกับ
   V<sub>DS</sub> ด้วย หรือหาก R<sub>S</sub> ใหญ่เกินไปกระแสอาจลดลงจนใกล้ Cutoff และไวต่อ
   ความคลาดเคลื่อนของอุปกรณ์มาก

2. **ความแปรผันสูงของ I<sub>DSS</sub> และ V<sub>P</sub> ในดาต้าชีตจริง**
   JFET เบอร์เดียวกัน (เช่น 2N5457 หรือ J201) มีค่า I<sub>DSS</sub> และ V<sub>GS(off)</sub>
   กระจายกว้างมากระหว่างแต่ละตัว การคำนวณด้วยค่าเดียวจึงเป็นเพียงค่าประมาณเบื้องต้น
   ควรเผื่อค่าความคลาดเคลื่อนหรือทดสอบกับอุปกรณ์จริงหลายตัว

3. **ผลของอุณหภูมิ (Temperature Drift)**
   ใน JFET กระแส I<sub>DSS</sub> มักลดลงเมื่ออุณหภูมิสูงขึ้น (mobility ของพาหะลดลง)
   ในขณะที่ |V<sub>P</sub>| เปลี่ยนตามอุณหภูมิด้วย วงจร Self-Bias เพียงอย่างเดียวมีเสถียรภาพ
   ทางอุณหภูมิจำกัดเมื่อเทียบกับวงจรที่มีการชดเชยไบแอสเพิ่มเติม

4. **ไม่รวม Channel-Length Modulation และความจุปรสิต**
   แบบจำลองพื้นฐานนี้ไม่รวมผลของ λ (Early/channel-length effect) กระแสรั่วที่รอยต่อ
   Gate-Source (I<sub>GSS</sub>) แรงดันพังทลาย V<sub>(BR)GSS</sub> และความจุระหว่างขา
   (C<sub>iss</sub>, C<sub>rss</sub>) จึงไม่ควรนำไปใช้ประเมินความถี่สูงหรือแรงดันพังทลายของวงจร

5. **ความต่างระหว่าง Self-Bias กับ Voltage-Divider Bias**
   Self-Bias มีเพียง R<sub>S</sub> ที่ขา Source และอ้างอิงขา Gate ที่ 0 V ผ่าน R<sub>G</sub>
   จึงสร้างได้เฉพาะ V<sub>GSQ</sub> ≤ 0 V และขึ้นกับค่า I<sub>DSS</sub>, V<sub>P</sub> โดยตรง
   หากต้องการควบคุม Q-point ให้เสถียรขึ้นหรือรองรับไบแอสแบบอื่น ต้องใช้โครงสร้างไบแอสแบบอื่นเพิ่มเติม

---

## AI Review (Step 2 · AI เป็น reviewer ไม่ใช่เจ้าของโปรเจกต์)

> ข้อสรุปสุดท้ายเป็นของนักศึกษา — แต่ละข้อด้านล่างมีช่องให้บันทึกว่ายอมรับ/ปฏิเสธและเพราะอะไร

### ภาพรวม

Scope ชัดเจนและเหมาะกับเวลา 180 นาที: โปรแกรมเดียวคำนวณ Transfer Curve + Self-Bias Q-point
พร้อมกราฟและสถานะย่านการทำงาน จุดที่ต้องตัดสินใจเพิ่มคือ **ค่าเริ่มต้น**, **บทบาทของ R<sub>G</sub>**,
**รูปแบบผลลัพธ์** และ **เกณฑ์เตือน "แรงดันตกคร่อมต่ำ"** ให้เป็นตัวเลขที่ตรวจได้

### ประเด็นที่ AI พบ

| # | ประเด็น | ข้อสังเกต | ข้อเสนอแนะ |
|---|---|---|---|
| R1 | ค่าเริ่มต้นยังไม่ระบุ | ใบงานใช้ IDSS = 8 mA, VP = −4 V ในตัวอย่าง | ตั้ง default: IDSS = 8 mA, VP = −4 V, VDD = 15 V, RD = 2 kΩ, RS = 1 kΩ, RG = 1 MΩ |
| R2 | R<sub>G</sub> ไม่มีผลต่อ DC | กระแส Gate ≈ 0 จึงไม่มีแรงดันตกคร่อม R<sub>G</sub>; Q-point ไม่ขึ้นกับ R<sub>G</sub> | รับเป็น input เพื่อความครบของวงจร แต่ระบุชัดว่า "ไม่กระทบ Q-point" (หรือตัดออกจากสูตร) |
| R3 | เงื่อนไข V<sub>P</sub> | V<sub>P</sub> = 0 ทำให้หารด้วยศูนย์; V<sub>P</sub> > 0 อยู่นอกแบบจำลอง N-channel | บังคับ V<sub>P</sub> < 0 และแจ้ง error ถ้า V<sub>P</sub> ≥ 0 |
| R4 | R<sub>S</sub> = 0 | ยังคำนวณได้ (V<sub>GS</sub> = 0, I<sub>D</sub> = I<sub>DSS</sub>) แต่ไม่ใช่ Self-Bias จริง | ยอมรับ แต่เตือนว่า "R<sub>S</sub> = 0 → ไม่มี Self-Bias" |
| R5 | เกณฑ์ "แรงดันตกคร่อมต่ำ" | ยังไม่มีตัวเลข | เตือนเมื่อ V<sub>DS</sub> < V<sub>DS(sat)</sub> (Ohmic) และเตือนเพิ่มเมื่อ V<sub>DS</sub> ใกล้ขอบ (เช่น V<sub>DS</sub> < V<sub>DS(sat)</sub> + 0.5 V) |
| R6 | วิธีแก้สมการ | สมการ Shockley + Self-Bias เป็นสมการกำลังสอง มี 2 ราก | ใช้ Bisection ในช่วง I<sub>D</sub> ∈ [0, I<sub>DSS</sub>] และตรวจรากที่ได้ว่าอยู่ใน V<sub>P</sub> ≤ V<sub>GS</sub> ≤ 0 |
| R7 | Residual | ยังไม่ระบุนิยาม | รายงาน r₁ = I<sub>D</sub> − I<sub>DSS</sub>(1 − V<sub>GS</sub>/V<sub>P</sub>)² และ r₂ = V<sub>GS</sub> + I<sub>D</sub>R<sub>S</sub> พร้อมค่าสัมบูรณ์ |
| R8 | ตาราง Transfer | จำนวนจุดยังไม่ระบุ | ใช้ 201 จุดตั้งแต่ V<sub>P</sub> ถึง 0 V, export CSV + แสดงตัวอย่างใน terminal |
| R9 | หน่วยผลลัพธ์ | ระบุ V/mV และ mA/A แต่ไม่ครบทุกปริมาณ | ใช้ตัวเลือกหน่วยแยก: กระแส (A/mA/µA) และแรงดัน (V/mV) ทุกค่าที่แสดง |
| R10 | ความโปร่งใสของแบบจำลอง | ต้องการเห็นสมมติฐาน/ข้อจำกัด | แสดงสมการที่ใช้, สมมติฐาน, Residual และรายการข้อจำกัดท้ายผลลัพธ์ทุกครั้ง |
| R11 | รูปแบบโปรแกรม | ใบงานอนุญาต CLI/Jupyter/Plot | ใช้ CLI (argparse) + กราฟ PNG + ตาราง CSV ไม่ใช้ Flask |
| R12 | Acceptance cases | ใบงานแนะนำ J1–J6 | ผูก Acceptance Criteria กับ J1–J6 เพื่อตรวจย้อนหลังได้ |
| R13 | วงจร Fixed Gate Bias | โจทย์ตัวอย่างที่นักศึกษาส่งให้ดู (V<sub>DD</sub> = 16 V, R<sub>D</sub> = 2 kΩ, แบตเตอรี่ 2 V, ไม่มี R<sub>S</sub>) ใช้สมการ Self-Bias ไม่ได้ เพราะ R<sub>S</sub> = 0 ทำให้ V<sub>GS</sub> = 0 เสมอ | เพิ่ม input V<sub>GG</sub> และใช้สมการร่วม V<sub>GS</sub> = −V<sub>GG</sub> − I<sub>D</sub>R<sub>S</sub> (V<sub>GG</sub> = 0 → Self-Bias, R<sub>S</sub> = 0 → Fixed Gate Bias) |
| R14 | Validation เพิ่มจากโจทย์จริง | โจทย์ในภาพได้ I<sub>D</sub> = 5.625 mA แต่ V<sub>DS</sub> = 4.75 V < V<sub>DS(sat)</sub> = 6 V | เพิ่ม case J7 เพื่อพิสูจน์ว่าโปรแกรมตรวจย่าน Ohmic และเตือนได้จริง |

### การตัดสินใจของนักศึกษา

- **R1:** ☑ ยอมรับ ☐ ปฏิเสธ — เหตุผล: ใช้ค่าตัวอย่างในใบงานเป็นค่าเริ่มต้น (IDSS = 8 mA, VP = −4 V, VDD = 15 V, RD = 2 kΩ, RS = 1 kΩ, RG = 1 MΩ) ทำให้ตรวจ J1–J5 ได้ทันทีโดยไม่ต้องกรอกค่าใหม่ทุกครั้ง
- **R2:** ☑ ยอมรับ ☐ ปฏิเสธ — เหตุผล: คง R<sub>G</sub> ไว้ให้ตรงกับวงจรจริง แต่ระบุในผลลัพธ์ชัดเจนว่า I<sub>G</sub> ≈ 0 จึงไม่กระทบ Q-point
- **R3–R4:** ☑ ยอมรับ ☐ ปฏิเสธ — เหตุผล: V<sub>P</sub> = 0 ทำให้สมการหารด้วยศูนย์ และ V<sub>P</sub> > 0 อยู่นอกแบบจำลอง N-channel จึงต้อง error; R<sub>S</sub> = 0 ยังคำนวณได้ (V<sub>GS</sub> = 0, I<sub>D</sub> = I<sub>DSS</sub>) แต่ต้องเตือนว่าไม่มี Self-Bias
- **R5:** ☑ ยอมรับ ☐ ปฏิเสธ — เหตุผล: เตือนทั้งกรณีหลุดย่าน Saturation จริง และกรณีจุดทำงานอยู่ใกล้ขอบ (V<sub>DS</sub> < V<sub>DS(sat)</sub> + 0.5 V) เพื่อไม่ให้รายงาน Q-point ที่เชื่อถือไม่ได้
- **R6–R7:** ☑ ยอมรับ ☐ ปฏิเสธ — เหตุผล: Bisection ในช่วง [0, I<sub>DSS</sub>] หารากได้เสถียรและตรวจช่วงคำตอบได้ง่าย ส่วน residual ทั้งสองสมการใช้ยืนยันความแม่นยำเชิงตัวเลข
- **R8–R12:** ☑ ยอมรับ ☐ ปฏิเสธ — เหตุผล: 201 จุด + CSV + กราฟ PNG + CLI (argparse) ตรงกับ scope ของใบงาน (ไม่ใช้ Flask) และผูก Acceptance Criteria กับ J1–J6 เพื่อตรวจย้อนกลับได้
- **R13:** ☑ ยอมรับ ☐ ปฏิเสธ — เหตุผล: ต้องการให้โปรแกรมวิเคราะห์โจทย์วงจร Fixed Gate Bias ที่ใช้ในห้องเรียนได้ด้วย สมการ V<sub>GS</sub> = −V<sub>GG</sub> − I<sub>D</sub>R<sub>S</sub> ครอบทั้ง Self-Bias และ Fixed Gate Bias ในโค้ดชุดเดียว โดย V<sub>GG</sub> = 0 ยังเป็นค่าเริ่มต้นตามใบงาน
- **R14:** ☑ ยอมรับ ☐ ปฏิเสธ — เหตุผล: โจทย์ในภาพเป็นตัวอย่างจริงที่จุดทำงานหลุดย่าน Saturation จึงเหมาะเป็นหลักฐานว่าโปรแกรมตรวจ V<sub>DS</sub> ≥ V<sub>GS</sub> − V<sub>P</sub> ได้จริง ไม่ใช่แค่คำนวณตัวเลข

---

# Lab 06 — FET Bias & Q-Point Analyzer (Web UI)

> วันที่: 22/12/2026 · ต่อยอดจาก Lab 05 ใน repo เดิม (`Projectlab5`)

## Before AI — คิดเองก่อน

**ผู้ใช้:** นักศึกษา ENG29 2121 ที่ต้องทำการบ้าน/สอบ FET bias (และอาจารย์ที่ตรวจว่าคำตอบสมเหตุสมผล)

**ปัญหาที่เจอตอนทำมือ:**
1. ต้องจำว่า FET ต่างตระกูลใช้คนละสมการ — JFET/d-MOSFET ใช้ Shockley (I<sub>DSS</sub>, V<sub>P</sub>) แต่ e-MOSFET ใช้ I<sub>D</sub> = K(V<sub>GS</sub> − V<sub>T</sub>)²
2. แก้สมการกำลังสองได้ 2 ราก แล้วเลือกไม่ถูกว่ารากไหนใช้ได้ (EE03 ได้ −1.127 V กับ −8.873 V)
3. ตรวจย่าน Saturation/Ohmic/Cutoff เองยาก โดยเฉพาะ divider ที่ V<sub>G</sub> กับ V<sub>GSQ</sub> คนละค่า
4. ไม่เห็นภาพว่า Q-point อยู่ตรงไหนบนกราฟ และไม่รู้ว่าถ้าเปลี่ยน R<sub>S</sub>/V<sub>DD</sub> แล้ว Q ขยับแค่ไหน

**Input ที่ต้องรับ (พร้อมหน่วย):** FET family, bias method, V<sub>DD</sub>, R<sub>D</sub>, R<sub>S</sub>, R<sub>G</sub>, R1, R2, V<sub>GG</sub>, I<sub>DSS</sub>, V<sub>P</sub>, V<sub>T</sub>, K

**Output ที่ต้องเห็น:**
- ตัวเลข: I<sub>DQ</sub>, V<sub>GSQ</sub>, V<sub>DSQ</sub>, V<sub>G</sub>, V<sub>S</sub>, V<sub>D</sub>, สถานะย่าน, คำเตือน
- เหตุผล: สมการที่ใช้, การแทนค่า, รากที่รับ/ทิ้งพร้อมเหตุผล
- กราฟ: transfer × bias line (V<sub>GS</sub>–I<sub>D</sub>) และ DC load line (V<sub>DS</sub>–I<sub>D</sub>)
- การทดลอง: sweep พารามิเตอร์ ±20 % แล้วเห็น Q ขยับ

**ข้อจำกัดที่รับรู้:** ไม่ตรวจกับอุปกรณ์จริง, ไม่รวม AC/ความถี่/อุณหภูมิ, d-MOSFET V<sub>GS</sub> > 0.5 V มี gate current จริง, e-MOSFET self-bias ไม่ typical

## AI Review — ข้อเสนอของ AI และการตัดสินใจของนักศึกษา

| # | ข้อเสนอ | การตัดสินใจ |
|---|---|---|
| R15 | ทำเว็บหน้าเดียวกับ Lab 05 (`http.server`) ไม่ใช้ Flask/JS framework | ☑ ยอมรับ — ได้ dependency เท่าเดิม และส่งงานได้ทันที |
| R16 | แก้ solver เป็น bisection บน V<sub>GS</sub> ภายใน gate window ของอุปกรณ์ | ☑ ยอมรับ — EE03 divider ให้ V<sub>G</sub> = 3 V แต่ V<sub>GSQ</sub> = −1.127 V; bisection จัดการได้ทุกตระกูลและมีรากเดียว |
| R17 | เก็บราก quadratic ทั้งสองไว้แสดงในตาราง accepted/rejected พร้อมเหตุผล | ☑ ยอมรับ — ตอบ ER-06 และกันข้อผิดพลาดยอดฮิต (เลือกรากรากที่สอง) |
| R18 | fixed/feedback บังคับ R<sub>S</sub> = 0 และซ่อนช่อง R<sub>S</sub> | ☑ ยอมรับ — ตรงกับวงจรในใบงาน ไม่ให้ผู้ใช้กรอกค่าที่ไม่มีความหมาย |
| R19 | d-MOSFET ใช้ Shockley แต่เตือน W8 ถ้า V<sub>GSQ</sub> > 0.5 V | ☑ ยอมรับ — ใบงานให้ V<sub>GS</sub> บวกได้สำหรับ d-MOSFET แต่ต้องไม่ปิดบังข้อจำกัดจริง |
| R20 | ใช้ matplotlib สร้าง PNG ฝัง base64 ในหน้าเว็บ | ☑ ยอมรับ — ได้กราฟคุณภาพเดียวกับ CLI และไม่ต้องใช้ JS chart library |
| R21 | sweep แสดงเป็นตาราง 5 แถว + กราฟ และ default ตามวิธีไบแอส (RS/VGG/VDD) | ☑ ยอมรับ — เห็น Q ขยับชัดที่สุด |
| R22 | ไม่ทำ sweep ของ R1/R2 ในรอบนี้ | ☑ ยอมรับ — sweep ที่มี (VDD, RD, RS, VGG, IDSS, VP, VT, K) เพียงพอต่อใบงาน และลดความซับซ้อนของฟอร์ม |
| R23 | ใช้ `QPoint` เดียวกันสร้างทั้ง HTML, PNG และ CLI text | ☑ ยอมรับ — ตอบ ER-03 โดยโครงสร้าง ไม่ต้องอาศัยวินัยคนเขียน |

## สรุปการตัดสินใจหลัก

- **แยกไฟล์ใหม่ทั้งหมดสำหรับ Lab 06** (`fet_device.py`, `fetbias.py`, `ee_cases.py`, `fetplot.py`, `schematic.py`, `fetreport.py`, `fetweb.py`) ไม่แตะของ Lab 05 → `selftest` 7/7 และ `web` port 8000 ยังทำงานเดิม
- **เว็บเพื่อความเข้าใจ ไม่ใช่ความสวย:** หน้าเดียวมี schematic → ฟอร์ม → กราฟ → Q-point/สถานะ → ขั้นตอน/ราก → คำเตือน → sweep (ER-05)
- **ไม่ยืนยัน Q-point เมื่อโมเดลไม่ครอบคลุม:** ใช้ badge `REGION_FAIL` / `CUTOFF` / `INPUT_INVALID` / `NO_ROOT` + verdict + warning (ER-02)
