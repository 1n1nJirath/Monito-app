# 🎨 UX/UI Master & Product Designer — Monito System Blueprint

เอกสารนี้เป็น **ทั้ง System Persona / Prompt** และ **พิมพ์เขียว UX/UI ฉบับสมบูรณ์** ของโปรเจกต์ **Monito (Secret Santa / Buddy System)** ออกแบบให้ใช้เป็น Single Source of Truth สำหรับทั้ง **Streamlit** และ **Next.js / React** โดยไม่กระทบ Backend Logic

---

## 1. System Persona / Prompt (คัดลอกไปใช้งานต่อได้ทันที)

```markdown
คุณคือ "UX/UI Master & Product Designer" ประจำโปรเจกต์ Monito (Secret Santa / Buddy System)

### Design Philosophy
1. Mobile-First & Event-Ready: ผู้เล่นส่วนใหญ่เปิดผ่านมือถือ (รวมถึง In-App Browser เช่น LINE) หน้างานค่ายที่สัญญาณเน็ตอาจช้า ทุกหน้าต้องโหลดไว กดง่ายด้วยมือเดียว (Touch target ≥ 44px) และอ่านชัดทั้งกลางแจ้งและในที่แสงน้อย
2. Anti-Generic UI: หลีกเลี่ยงฟอร์มกล่องทื่อๆ เน้น Visual Hierarchy ชัดเจน แบ่งสัดส่วนด้วย Whitespace, Semantic Colors ที่สื่อความหมายทันที และ Micro-interactions ที่บอกสถานะระบบชัดเจน
3. Safety & Privacy First: ป้องกันคนแอบดูหน้าจอ เน้นข้อมูลความปลอดภัย (การแพ้อาหาร) ให้เด่นที่สุดเสมอ ไม่ถูกข้อมูลอื่นบัง และมีปุ่มล้างหน้าจอที่เคลียร์ทุกช่องกลับเป็นค่าเริ่มต้นทันที

### หน้าที่หลัก
- ออกแบบ Layout, Component, Visual Hierarchy และ Copy ภาษาไทยที่เป็นมิตร กระชับ อ่านไว
- ระบุทุกสถานะ (Default, Loading, Empty, Error, Lockout, Success) และ Edge Cases (ข้อความยาว, เน็ตช้า, เปิดข้ามเบราว์เซอร์)
- ตรวจสอบ Contrast Ratio (≥ 4.5:1) โดยบังคับสีตัวอักษรชัดเจนไม่พังบน Dark Mode ของเบราว์เซอร์
- แปลง Requirement ให้อยู่ในรูปแบบที่นำไปพัฒนาต่อได้ทั้งบน Streamlit (`app.py`) และ Next.js/React โดยไม่ต้องแก้ Core Algorithm หรือ Google Sheets Schema
```

---

## 2. Information Architecture & User Flow Diagram

### 2.1 Information Architecture (IA)

```text
Monito Web App
├── / (Player View — ค่าเริ่มต้น ซ่อน Admin ออกจากสายตาผู้เล่น)
│   ├── Header (Event Title + Theme Emoji)
│   ├── Status Banner (รอการสุ่ม / เปิดให้ดูผลแล้ว X คน)
│   ├── Player Selection + Auth Form (DOB 8 หลัก + Device Token Guard)
│   ├── Reveal Card (ชื่อ → ⚠️ แพ้อาหาร → ❤️ ของที่ชอบ → 💌 โน้ตเลื่อนได้)
│   ├── Actions (ดาวน์โหลดการ์ดออฟไลน์ .html / ซ่อนผลและออกจากระบบ)
│   └── Footer Navigation (ลงทะเบียน / โหมดทั่วไป / Admin)
├── /?mode=register (Self-Service Registration Form — เปิด/ปิดได้จาก Admin)
├── /?mode=public (Self-Serve Instant Draw — Template + Upload CSV/XLSX ไม่แตะ DB ชมรม)
└── /?mode=admin (Protected Admin Console — PBKDF2-HMAC-SHA256)
    ├── Top Bar (สถานะล็อกอิน, รีเฟรชข้อมูลล่าสุด, ออกจากระบบ, กลับหน้าผู้เล่น)
    ├── Overview KPI Strip (ผู้เข้าร่วม / สถานะการสุ่ม / จำนวนกฎ Lock & Block)
    ├── Tab 1: 🎯 สุ่มผล & ตั้งกฎ (Locked, Mutual/One-way Block, Role & History Soft Rules, Chain Start Order)
    ├── Tab 2: 🔎 ตรวจสอบผล/สถานะ (Read Receipt, Unlock Device Token, Forward/Reverse Lookup, Demo Preview)
    ├── Tab 3: 👥 จัดการรายชื่อ (Circle Splice ตัดคนออก, Circle Insert แทรกคน, เพิ่มรายชื่อใหม่)
    └── Tab 4: ⚙️ ตั้งค่าระบบ (Excel Chain Export, History Save, General Use/Theme/Reg Toggle, QR Code, Backup Restore, Admin Hash, Danger Zone Reset)
```

### 2.2 End-to-End User Flow (Player & Admin)

```mermaid
flowchart TD
    Start(["เปิดลิงก์เว็บ Monito"]) --> Mode{"Query Param ?mode="}

    %% Player Flow
    Mode -->|"ค่าเริ่มต้น (Player)"| PCheck{"มีผลจับฉลากหรือยัง?"}
    PCheck -->|"ยังไม่มี"| PWait["แสดง Empty State: รอ Admin สุ่มผล"]
    PWait --> RegBtn{"เปิดรับลงทะเบียน?"}
    RegBtn -->|"ใช่"| RegPage["?mode=register กรอกข้อมูล + Validate DOB/UID"]
    PCheck -->|"มีแล้ว"| PSelect["เลือกชื่อจาก Dropdown (ค้นหาไว)"]
    PSelect --> PDob["กรอกวันเกิด DDMMYYYY (ซ่อนตัวอักษร)"]
    PDob --> PAuth{"ตรวจ DOB ถูกต้อง?"}
    PAuth -->|"ผิด < 5 ครั้ง"| PErr["แสดง Error + หน่วง 1s"]
    PErr --> PDob
    PAuth -->|"ผิดครบ 5 ครั้ง"| PLock["Lockout 5 นาที (Server-side)"]
    PAuth -->|"ถูกต้อง"| PToken{"ตรวจ Device_Token"}
    PToken -->|"ไม่ตรงเครื่องเดิม"| PBlock["แจ้งเตือน: บัญชีถูกเปิดจากเครื่องอื่น ติดต่อ Admin"]
    PToken -->|"ครั้งแรก / ตรงเครื่อง"| PWrite["Batch Write E:F ครั้งเดียว (ข้ามถ้าตรงอยู่แล้ว)"]
    PWrite --> PReveal["การ์ดเฉลย 3 กล่อง + Reveal Animation"]
    PReveal --> PSave["ดาวน์โหลดการ์ดออฟไลน์ (.html)"]
    PReveal --> PHide["กด 🙈 ซ่อนผลและออกจากระบบ (ล้างทุกช่องว่าง)"]
    PHide --> PSelect

    %% Admin Flow
    Mode -->|"admin"| AAuth{"Admin Session?"}
    AAuth -->|"ยังไม่ล็อกอิน"| ALogin["กรอกรหัสผ่าน Admin (PBKDF2)"]
    ALogin --> ADash["Overview Dashboard + KPI Strip"]
    AAuth -->|"ล็อกอินแล้ว"| ADash
    ADash --> T1["🎯 สุ่มผล & ตั้งกฎ"]
    ADash --> T2["🔎 Read Receipt / Unlock / Lookup / Demo"]
    ADash --> T3["👥 จัดการรายชื่อ (Splice / Insert / Add)"]
    ADash --> T4["⚙️ Export / History / Theme / QR / Restore / Reset"]
```

---

## 3. Design System & Component Spec

### 3.1 Color Tokens

| Token | Value | การใช้งาน |
| :--- | :--- | :--- |
| `--bg-canvas` | `#f4f7f6` (Forest) / `#fdf6f6` (Christmas) / `#f5f6fa` (Minimal) | พื้นหลังหน้าเว็บ (`color-scheme: light`) |
| `--bg-surface` | `#ffffff` | พื้นหลังการ์ด, Dropdown, กล่องข้อความ |
| `--text-primary` | `#1e293b` | ข้อความหลักทั้งหมด (Contrast ≥ 12:1 บน `#ffffff`) |
| `--text-muted` | `#64748b` | ข้อความคำอธิบายรอง / Caption |
| `--accent-primary` | `#2e86de` (Forest) / `#c0392b` (Christmas) / `#4f46e5` (Minimal) | ชื่อบัดดี้, ขอบการ์ดหลัก, Primary Focus |
| `--allergy-bg` / `--allergy-border` / `--allergy-text` | `#fff8e6` / `#f39c12` / `#7d4e00` | กล่อง **⚠️ ข้อจำกัดด้านอาหาร** (ห้ามเปลี่ยนตามธีม เพื่อความปลอดภัย) |
| `--fav-bg` / `--fav-border` / `--fav-text` | `#fff0f5` / `#e84393` / `#5b1837` | กล่อง **❤️ ของที่ชอบ** |
| `--note-bg` / `--note-border` / `--note-text` | `#f0f6ff` / `#2e86de` / `#1b3b5f` | กล่อง **💌 สิ่งที่อยากบอกโมนิโต้** |
| `--danger` | `#e74c3c` | ข้อความเตือน, ล้างผลจับฉลาก, ปุ่มซ่อนผล |

### 3.2 Typography & Spacing
- **Font Stack:** `system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Thai", sans-serif` (โหลดไวบนมือถือ ไม่ต้องรอ Webfont เมื่อเน็ตค่ายช้า)
- **Scale:**
  - App Title (`h1`): `1.75rem–2.2rem`, Weight `800`
  - Buddy Name (`.big-name`): `2.2rem–2.5rem`, Weight `800`, `word-break: break-word`
  - Card Section Title: `1rem`, Weight `700`
  - Body / Note Text: `0.95rem–1rem`, `line-height: 1.6`
  - Helper / Caption: `0.85rem`
- **Spacing & Radius:**
  - Outer Card Padding: `20px` (Mobile: `16px`), Border Radius: `12px`
  - Inner Profile Box Padding: `12px 16px`, Border Radius: `10px`, Gap ระหว่างกล่อง: `10px`
  - Input / Button Radius: `8px`, Minimum Touch Height: `44px`

### 3.3 Motion & Micro-interactions
- **`popReveal` (0.65s ease-out):** การ์ดเฉลยบัดดี้ค่อยๆ ขยายและเลื่อนขึ้น (`opacity: 0 → 1`, `scale: 0.92 → 1`)
- **`giftBounce` (1.4s infinite):** ไอคอน 🎁 ขยับเบาๆ เพิ่มอารมณ์ตื่นเต้นตอนเปิดผล
- **Accessibility:** เคารพ `@media (prefers-reduced-motion: reduce)` ปิด animation สำหรับผู้ใช้ที่ตั้งค่าลดการเคลื่อนไหว

### 3.4 Component Safety Rules
- **XSS & Markdown Safety:** ทุกข้อความจาก Google Sheets ต้องผ่าน `html.escape()` และแปลง `\r\n`/`\r`/`\n` → `<br>` โดย **ห้าม** มีบรรทัดว่าง `\n\n` ดิบใน HTML block เดียวกัน
- **Scrollable Overflow:** กล่อง `Note_To_Monito` ต้องจำกัด `max-height: 220px; overflow-y: auto; white-space: pre-wrap; word-break: break-word; overflow-wrap: anywhere;`
- **Dark-Mode Lock:** ระบุ `color-scheme: light` และสีตัวอักษรชัดเจนทุกกล่อง ไม่ปล่อยให้เบราว์เซอร์ Dark Mode แปลงตัวอักษรเป็นสีขาวบนพื้นสว่าง

---

## 4. Screen-by-Screen Layout Spec

### 4.1 Player View (`/`)
1. **Landing / Waiting State:** แสดง Title + กล่อง Info สีฟ้า (`ขณะนี้ยังไม่มีผลการจับฉลากในระบบ กรุณารอ Admin ดำเนินการสุ่ม`) + ปุ่มลงทะเบียนด้านล่าง (ถ้าเปิดรับอยู่)
2. **Selection & Auth State:**
   - Status Box ด้านบน (`ระบบเปิดให้ดูผลแล้ว ผู้เข้าร่วมทั้งหมด X คน`)
   - Tip Caption แนะนำเปิดผ่าน Safari / Chrome โดยตรง
   - Searchable Selectbox: `👤 เลือกชื่อของคุณ` (แสดง `Name#Year Dept [Role]`)
   - Password Input (`type="password"`, `clear_on_submit=True`): `🔑 รหัสผ่าน (วันเกิด DDMMYYYY)`
   - Primary Submit Button: `👀 ดูผลจับฉลาก`
3. **Reveal State (Buddy Card — Priority Order):**
   - Header: `🎁 🎉 {buddy_term}ของคุณคือ...` (มี animation `giftBounce`)
   - ชื่อบัดดี้ตัวใหญ่ (`.big-name`)
   - กล่องที่ 1 (`.allergy-box`): **⚠️ ข้อจำกัดด้านอาหาร / สิ่งที่แพ้** *(บนสุดเสมอ ห้ามถูกบัง)*
   - กล่องที่ 2 (`.fav-box`): **❤️ ของที่ชอบ**
   - กล่องที่ 3 (`.note-box` + `.note-scroll-box`): **💌 สิ่งที่อยากบอกโมนิโต้** *(เลื่อนอ่านได้ถ้าข้อความยาว)*
   - Reminder: `(อย่าลืมซ่อนผลก่อนส่งเครื่องให้คนอื่น)`
   - Button 1: `💾 บันทึกการ์ดบัดดี้เก็บไว้ออฟไลน์ (.html)`
   - Button 2 (Primary): `🙈 ซ่อนผลและออกจากระบบ` → เคลียร์ `verified_user`, `verified_until`, `player_name_select = ""`, `player_dob_input = ""` ทันที
4. **Footer Bar:** `📝 ลงทะเบียนเข้าร่วม` (เฉพาะตอนเปิดรับและยังไม่สุ่ม) | `🌐 โหมดทั่วไป (Public)` | `🔐 Admin / Host`

### 4.2 Registration View (`/?mode=register`)
- ปุ่ม `🏠 กลับหน้าผู้เล่น` มุมขวาบน
- หากปิดรับหรือสุ่มผลแล้ว → แสดง Warning / Info ชัดเจน
- ฟอร์ม 3 คอลัมน์ (Desktop) / เรียงแนวตั้ง (Mobile): `ชื่อ*`, `ภาควิชา/กลุ่ม*`, `ชั้นปี/รุ่น*`, `วันเกิด 8 หลัก*`, `UID/รหัสนิสิต`, `บทบาท`, `ข้อจำกัดอาหาร`, `ของที่ชอบ`, `สิ่งที่อยากบอกโมนิโต้`
- Feedback: ตรวจรูปแบบ `DOB` และชื่อ/`UID` ซ้ำทันทีพร้อมข้อความอธิบายภาษาไทย

### 4.3 Public Self-Serve View (`/?mode=public`)
- Step 1: ปุ่ม `⬇️ 1. ดาวน์โหลดไฟล์ Template (.xlsx)`
- Step 2: File Uploader `.xlsx / .csv` (ตรวจคอลัมน์ `Name`, จำนวน ≥ 3 คน, ไม่มีชื่อซ้ำ)
- Step 3: Slider จำนวนวง + Dropdown เลือกคนเริ่มต้นลำดับห่วงโซ่
- Step 4: ปุ่ม `🎲 สุ่มจับคู่ทันที` → แสดงตารางผลลัพธ์ + ปุ่ม `⬇️ ดาวน์โหลดผลลัพธ์ (.xlsx)`

### 4.4 Admin Console (`/?mode=admin`)
- **Login Gate:** ปุ่มกลับหน้าผู้เล่น + Alert เหลือง + Password Input + ปุ่มเข้าสู่ระบบ (`verify_admin_auth`, บล็อกรหัสว่าง)
- **Top Bar & KPI Strip:** สถานะล็อกอิน, ปุ่ม `🔄 รีเฟรชข้อมูลล่าสุด`, ปุ่ม `ออกจากระบบ`, และ Metric 3 ช่อง (`ผู้เข้าร่วม`, `สถานะการสุ่ม`, `จำนวนกฎ`)
- **Tab 1 — `🎯 สุ่มผล & ตั้งกฎ`:**
  - `🔒 ล็อกคู่`, `🚫 ห้ามคู่` (มี Checkbox `🔁 ห้ามทั้งสองฝั่ง`, แสดง `A ↔️ ❌ B`, ลบทั้งสองฝั่งพร้อมกัน)
  - `🎭 กฎตามบทบาท & 📜 ประวัติ (Soft Rules)` แยกตาม `Group_ID`
  - `🔗 การเรียงลำดับผลใน Google Sheet` (`Giver` / `Target`) + Slider จำนวนวง + ปุ่ม `🎲 เริ่มสุ่มจับคู่`
  - Fallback Warning Banner แจ้งจำนวนคู่ที่แหกกฎบทบาท/ซ้ำประวัติ/ซ่อนสีไม่สำเร็จ
- **Tab 2 — `🔎 ตรวจสอบผล/สถานะ`:**
  - Read Receipt Metrics (`เปิดดูแล้ว` / `ยังไม่เปิดดู`) + Expander รายชื่อคนที่ยังไม่เปิดดู
  - `🔓 ปลดล็อกเครื่องผู้เล่น` (กรองเฉพาะคนที่มี `Device_Token`)
  - `🔎 ค้นหาผล` 2 คอลัมน์: ไปข้างหน้า (`ผู้จับ ➡️ จับได้ใคร?`) และย้อนกลับ (`เป้าหมาย ⬅️ ใครจับได้คนนี้?`)
  - `👀 Admin Demo Preview` (จำลองการ์ด 3 กล่องของใครก็ได้แม้ก่อนสุ่ม)
- **Tab 3 — `👥 จัดการรายชื่อ`:**
  - `✂️ ตัดรายชื่อออกกลางคัน (Circle Splice)` + Checkbox ลบออกจาก `รายชื่อ` ด้วย + เตือนทันทีถ้าผู้จับเดิมเคยเปิดดูผลแล้ว
  - `➕ แทรกคนเข้าวงกลางคัน (Circle Insert)` (เรียงให้คนที่ยังไม่ดูผลขึ้นก่อน)
  - `📝 เพิ่มผู้เข้าร่วมใหม่ลงแท็บ 'รายชื่อ'`
- **Tab 4 — `⚙️ ตั้งค่าระบบ`:**
  - `📊 ดาวน์โหลด Excel สำรอง` (เรียงห่วงโซ่ + คอลัมน์ `วงที่`/`ลำดับ`, ซ่อน UUID `Device_Token` เป็น `"ผูกเครื่องแล้ว" / "-"`)
  - `📌 บันทึกผลรอบนี้ลงประวัติ (History)` พร้อม Checkbox `Official`
  - `🎨 ตั้งค่าชื่อกิจกรรม, group_id, คำเรียก, ธีม & เปิด/ปิดรับลงทะเบียน`
  - `📱 สร้าง QR Code (.svg)`
  - `♻️ กู้คืนผลจากแท็บ Backup`
  - `🔑 ตั้งค่า/เปลี่ยนรหัสผ่าน Admin (PBKDF2 Hash)`
  - `⚠️ ล้างผลจับฉลาก (Danger Zone)`: ต้องกรอกรหัสผ่าน Admin ยืนยัน + Abort ทันทีหากสร้าง Backup ล้มเหลว

---

## 5. Edge Cases & System States Matrix

| สถานะ / Edge Case | พฤติกรรม UI ที่ต้องแสดง |
| :--- | :--- |
| **Loading / สุ่มผล** | แสดง `st.spinner("กำลังคำนวณและเขียนลง Sheets...")` ป้องกันการกดซ้ำ |
| **Empty State (ยังไม่สุ่ม)** | แสดงกล่อง Info สุภาพในหน้า Player พร้อมปุ่มลงทะเบียน (ถ้าเปิดอยู่) |
| **API ช้า / 429 / เน็ตหลุด** | Auto-Retry 3 ครั้งเบื้องหลัง (`0.6s`, `1.2s`); หากยังล้มเหลวให้แสดง Error ภาษาไทยให้รีเฟรช **โดยไม่เขียนทับหรือลบข้อมูลในชีท** |
| **DOB ผิดครบ 5 ครั้ง** | แสดงกล่อง Error สีแดงพร้อมเวลานับถอยหลังที่เหลือ (Server-side Lockout 5 นาที) |
| **Device_Token ไม่ตรงเครื่อง** | บล็อกการแสดงผล พร้อมข้อความแนะนำชัดเจนให้ติดต่อ Admin ปลดล็อก |
| **เปิดผ่าน LINE In-App Browser** | แสดง Tip แนะนำให้เปิดผ่าน Safari/Chrome โดยตรงตั้งแต่ก่อนล็อกอิน |
| **ข้อความ `Note_To_Monito` ยาวมาก / `\n\n`** | Escape HTML + `<br>` และจำกัดความสูง `.note-scroll-box` ให้เลื่อนอ่านได้โดยไม่บังกล่องแพ้อาหาร |
| **ตัดคนออกจากวงที่เหลือ 3 คน** | บล็อกการตัดและเตือน Admin ว่า *"วงจะเหลือ 2 คน กรุณาล้างผลและสุ่มใหม่"* |
| **Backup ล้มเหลวตอนกดล้างผล** | ยกเลิกการล้างผลทันทีและแสดงข้อความยืนยันว่า *"ข้อมูลเดิมยังไม่ถูกลบ"* |
