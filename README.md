# Clover

[English](#english) | [ภาษาไทย](#ภาษาไทย)

## English

A glowing 3D four-leaf clover made entirely of text characters, built with Python and NumPy.
The plant sprouts, opens its four leaves one by one, turns slowly, then dissolves into drifting characters.

See the sample: [clover.mp4](clover.mp4) (10 seconds, 720x1280, 30 fps, no sound)

### Install and run

```
pip install numpy pillow imageio imageio-ffmpeg
python clover.py
```

This creates `clover.mp4`. To preview a single frame, pass a time in seconds. This creates `clover.png`.

```
python clover.py 5
```

### Settings

Edit these at the top of `clover.py`.

| Setting | Meaning |
| --- | --- |
| `SECONDS` | Video length in seconds. The dissolve always comes at the end. |
| `LEAVES` | Number of leaves on the main clover |
| `SPIN` | Rotation speed. Use `0` to keep it still. |
| `GREEN`, `LIGHT`, `PALE` | Colors of the leaf, the veins and the pale band |
| `GOLD` | Color of the floating sparks |
| `SMALL` | Number of small three-leaf clovers around it |
| `SPARKS` | Number of floating sparks |

### How it works

1. Heart-shaped leaves are generated from a formula, then folded and opened in 3D.
2. The points are projected onto the screen, and points hidden behind other leaves are removed.
3. One character is drawn at each point, using the text of the script itself.
4. A blurred copy of the image is added on top to create the glow.

## ภาษาไทย

โคลเวอร์สี่ใบ 3D ที่สร้างจากตัวอักษรเรืองแสงด้วย Python และ NumPy
ต้นไม้งอกขึ้น คลี่ใบทีละใบจนครบสี่ใบ หมุนช้าๆ แล้วสลายเป็นตัวอักษร

ดูตัวอย่างได้ที่ [clover.mp4](clover.mp4) (10 วินาที, 720x1280, 30 fps, ไม่มีเสียง)

### ติดตั้งและรัน

```
pip install numpy pillow imageio imageio-ffmpeg
python clover.py
```

จะได้ไฟล์ `clover.mp4` ถ้าอยากดูภาพนิ่งก่อน ให้ใส่วินาทีที่ต้องการ จะได้ไฟล์ `clover.png`

```
python clover.py 5
```

### ค่าที่ปรับได้

อยู่ด้านบนของ `clover.py`

| ค่า | ความหมาย |
| --- | --- |
| `SECONDS` | ความยาวคลิป (วินาที) ช่วงสลายจะอยู่ท้ายคลิปเสมอ |
| `LEAVES` | จำนวนใบของต้นใหญ่ |
| `SPIN` | ความเร็วหมุน ใส่ `0` ถ้าอยากให้อยู่นิ่ง |
| `GREEN`, `LIGHT`, `PALE` | สีใบ เส้นใบ และแถบอ่อนบนใบ |
| `GOLD` | สีละอองแสง |
| `SMALL` | จำนวนโคลเวอร์สามใบรอบๆ |
| `SPARKS` | จำนวนละอองแสง |

### วิธีทำงาน

1. สร้างใบรูปหัวใจจากสูตร แล้วพับและคลี่ในสามมิติ
2. ฉายจุดลงจอ และตัดจุดที่ถูกใบอื่นบังออก
3. วาดตัวอักษรหนึ่งตัวต่อหนึ่งจุด โดยใช้ข้อความจากโค้ดของตัวเอง
4. เบลอภาพซ้อนทับให้เรืองแสง
