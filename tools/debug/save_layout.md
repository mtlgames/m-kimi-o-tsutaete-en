# Save File Layout (`BISLPS-00393`, PS1 Memory Card)

Verified against `SLPS_003.93` (`0x80020634`, `0x800208DC`, `0x80020F84`, `0x80020FD0`, `0x800224B4`, `0x80022858`) and a real game-written save (`work/saves/base.mcd`).

## Block Layout (1 PS1 Memory Card Block = 8,192 bytes)

- **Directory filename:** `BISLPS-00393` (state `0x51`, size `0x2000` = 1 block).
- **Save title (Shift-JIS, block `+0x04..0x43`):** `　ｍ　～　君を伝えて　～　` (from EXE `0x8006CF74`).

| Block Offset | Size | Logical Buf Offset | Contents |
|---|---:|---:|---|
| `0x000..0x1FF` | `0x200` | `0x000..0x1FF` | Standard PS1 `SC` header (`53 43 13 01`), 64-byte Shift-JIS title, 32-byte CLUT, 3-frame `M_ICON.TIM` |
| `0x200..0x2FF` | `0x100` | *(separate)* | Checksum block: `+0x00` & `+0x7C` = `u32(0x1548)`; `+0x04..0x33` = 6× `(u32 hash9, u32 hash21)` |
| `0x300..0x303` | `0x004` | `0x200..0x203` | Global clear flags (`0x800AE300..0x800AE303`; byte `+3` bit0=Takami, bit1=Kaoru, bit2=Miyuki; `0x07` unlocks Mayumi) |
| `0x304..0x86F` | `0x56C` | `0x204..0x76F` | Save Slot 0 |
| `0x870..0xDDB` | `0x56C` | `0x770..0xCDB` | Save Slot 1 |
| `0xDDC..0x1347` | `0x56C` | `0xCDC..0x1247` | Save Slot 2 |

## Checksum Algorithm (`0x80020FD0`)

Concatenate `buf = block[0x000:0x200] + block[0x300:0x1548]` (`len = 0x1448` bytes). Split into 1,024-byte (`0x400`) chunks (five full chunks + one 72-byte tail = 6 chunks). For each chunk:

```python
a3 = 0
t0 = 0
for b in chunk:
    a3 = (a3 * 9 + b) & 0xFFFFFFFF
    t0 = (t0 * 21 + b) & 0xFFFFFFFF
```

Store the 6 `(a3, t0)` little-endian `u32` pairs at `block[0x204..0x233]`, and `u32(0x1548)` at `block[0x200]` and `block[0x27C]`.

## Per-Slot Layout (`0x56C` = 1,388 bytes)

| Slot Offset | Size | RAM Address | Contents |
|---|---:|---|---|
| `+0x000` | `0x0A` | `0x800C2FD0` | Player surname (NUL-terminated Shift-JIS) |
| `+0x00A` | `0x0A` | `0x800C2FDA` | Player given name (NUL-terminated Shift-JIS) |
| `+0x014` | `1` | `0x800C2FE4` | Birthday month (`1..12`) |
| `+0x015` | `1` | `0x800C2FE5` | Birthday day (`1..31`) |
| `+0x016` | `1` | `0x800C2FE6` | Blood type (`0=A, 1=B, 2=O, 3=AB`) |
| `+0x017..0x01A` | `4` | `0x800C2FE7` | Basic stats (`u8` 0..99): Academics, Athletics, Stamina, Appearance |
| `+0x01B..0x022` | `8` | `0x800C2FEB` | Personality stats (`u8` 0..99): Kindness, Strictness, Passion, Calm, Devotion, Pride, Realism, Idealism |
| `+0x025` | `1` | `0x800C2FF5` | Active heroine route (`0=Takami, 1=Kaoru, 2=Miyuki, 3=Mayumi, 0xFF=empty`) |
| `+0x027` | `1` | `0x800C2FF7` | Sick days remaining |
| `+0x028` | `4` | `0x800C2FF8` | Money (`u32`, yen) |
| `+0x044..0x053` | `16` | `0x800C36F8` | 4 heroines × 4 bytes (`feeling0`, `Progress`, `humor`, `LastFace`) |
| `+0x054..0x083` | `48` | `0x800C19D0` | Inventory flags / item table |
| `+0x084..0x093` | `16` | `0x800C35F0` | Calendar state: `+0` month, `+1` day, `+2` hour, `+4` school-day, `+5` dow, `+7` day_index (`0..84`), `+8` pending event `s16`, `+A` ending branch `s16`, `+C` diary last-page index `s16` |
| `+0x094..0x543` | `0x4B0` | `0x800D00C4` | Diary history array (10 B/entry: `s16 msg1`, `s16 msg2`, ...) |
| `+0x544..0x547` | `4` | `0x800AE3EC` | Pending date flag (`0=none, 2=date ready, 3=date done`) |
| `+0x548..0x557` | `16` | `0x80068838` | Owned gift item IDs (`u8` 0..19) |
| `+0x558..0x55B` | `4` | `0x800AD9F4` | Owned gift item count (`u32`) |
