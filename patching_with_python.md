# Just copy this cmd command

py patch_2018_exe.py dmc1.exe dmc1_fixed.exe

# Editing the exe with Python

`patch_2018_exe.py` is plain Python 3 with no extra modules. It reads your 2018 `dmc1.exe` into memory as a list of
bytes, changes some of them, adds a few new parts, and writes the result to a new file. Nothing runs inside the game.
This page goes through how it does that, starting with a 20-line example.

## Three things to know first

- **An exe is a file of bytes, and part of it is machine code.** A disassembler turns bytes into instructions. For
  example, `41 b9 30 75 00 00` is `mov r9d, 30000`.
- **Numbers are stored backwards (little-endian).** 30000 is 0x7530, so it is stored as `30 75 00 00`. 120000 is
  0x1D4C0, stored as `c0 d4 01 00`. Python's `struct.pack('<I', 30000)` gives you those 4 bytes.
- **An address in memory is not the same as a position in the file.** Cheat Engine shows `dmc1.exe+1ABDB`. The exe's
  header has a section table that says where each part goes: `.text` (the code) is loaded at +0x1000 but stored at
  0x400 in the file. So the file position is `address - 0x1000 + 0x400`.

## Patch example

`example_patch.py` (next to this file) is fix 1 on its own. It changes the size of the draw buffers from 30000 points
to 120000, which is the number in 9 instructions:

```python
import hashlib, struct, sys

src, dst = sys.argv[1], sys.argv[2]
b = bytearray(open(src, 'rb').read())                      # the whole exe as bytes we can change
assert hashlib.md5(b).hexdigest().startswith('9eebaa6a'), 'not the 2018 exe'

def OFF(rva):                                               # dmc1.exe+X in memory -> where it is in the file
    return rva - 0x1000 + 0x400

SITES = {0x1ABDB: 'mov r9d', ..., 0x1ACA3: 'mov r8d'}      # each one ", 30000"
for rva, ins in SITES.items():
    o = OFF(rva)
    op = b'\x41\xb9' if ins == 'mov r9d' else b'\x41\xb8'
    assert b[o:o + 6] == op + struct.pack('<I', 30000), hex(rva)   # check the bytes are what we expect first
    b[o + 2:o + 6] = struct.pack('<I', 120000)                     # then write the new number

open(dst, 'wb').write(b)
print(hashlib.md5(b).hexdigest())
```

Run it with `py example_patch.py dmc1.exe test.exe` on your original 2018 exe. It prints `604dd7b9...`, the same exe as
the first big-buffers fix. The `assert` lines are the safety net: if the file isn't exactly the exe this was written
for, it stops before writing anything.

## How patch_2018_exe.py is laid out

**1. The comment at the top** lists every fix: what it does, why, and the addresses involved.

**2. Open and check:** the same as the example, plus a check of the exe's build timestamp (0x5AB4CAD1).

**3. Three small helpers** used everywhere:
- `expect(rva, hex)` checks that the bytes at an address are what they should be before anything is changed.
- `riprel` / `setrip` read and change a **rip-relative** instruction. In x64, `lea rdx, [rip + X]` stores X, the
  distance from the next instruction to the target, not the target itself. So to move a list somewhere else, you
  change that distance.

**4. Fixes that only change bytes in place** (1, 3, 7, 10, 12, 19, 20) are like the example. Fix 20 is the smallest:
in 7 places `48 63 c2` (`movsxd rax, edx`, which copied bit 31 into bits 32 to 63) becomes `89 d0 90` (`mov eax, edx;
nop`), the same 3 bytes (or `48 63 c1` becomes `89 c8 90` where the register is ecx). Fix 19 changes text, not code: `.WMV` becomes `.WEBM` in the 30 video paths and the video
type table, which are in `.rdata` (stored at `address - 0x1800` in the file). Fix 3 changes the 19 checks
`cmp word [reg+0xf9e], 0x4f` to 0x7f. Fix 10 replaces `or eax, -1; ret` (give back -1) with `push 0x7f; pop rax; ret`
(give back the spare light), which is the same 4 bytes.

**5. Fixes that need more memory get new data sections.** The section table is a list of 40-byte entries in the
header (name, size, address in memory, size and position in the file, flags). `addsection()` writes one more entry,
raises the section count, and raises SizeOfImage (the memory the exe takes once loaded). `.tex2` and `.lim2` have a
file size of 0: Windows gives them zero-filled memory when it loads the exe, so they add nothing to the file. Then the
code that used an old list is pointed at the new one. For example, fix 2 changes 8 `lea` instructions with `setrip`.

Your exe's section table ends with:
```
.reloc  memory +0x4D11000, file 0x607600
```
and the fixed one adds:
```
.tex2   memory +0x4D18000, 64 KB, nothing in the file      (fix 2's texture list)
.lim2   memory +0x4D28000, 0x7D720 bytes, nothing in file  (fixes 4, 5, 8, 14, 18's lists and flags)
.text2  memory +0x4DA6000, 0x5F0 bytes, file 0x60E200, flags 0x60000020 (code, run, read)
```

**6. Fixes that need new code go in `.text2`.** The script builds it in `code = bytearray()`, one fix after another;
`here()` gives the address of the next byte. Tiny pieces are written byte by byte. For example, `b'\xe9' + rel(...)` is
a `jmp`: E9, then the 4-byte distance to the target. Bigger pieces I write in assembly, turn into bytes with an
assembler (keystone) on my side, and paste into the script as hex, with the assembly written in the comment above.
That's why `CODE15 = bytes.fromhex('e8b3feffff803d...')` looks the way it does, and why you don't need keystone to run it.

**7. Putting `.text2` into the file.** A code section needs real bytes in the file. The file ends with its
signature certificate (at 0x60E200, 0x17D0 bytes), and a field in the header (the security directory) says where it
is. The script cuts the certificate off, appends the code padded to a multiple of 0x200, puts the certificate back
after it, and updates that field. Then it adds the `.text2` entry to the section table and raises SizeOfImage and
SizeOfCode. The certificate no longer matches the changed file, which is why Windows may ask you to Unblock it.

**8. Hooking the game's code into the new code.** The loop near the end goes over every site. Each one gets `E9`
(jmp) or `E8` (call), plus the 4-byte distance `target - (site + 5)`. The rest of the replaced instruction is filled
with `90` (nop). For fix 15's site:

```
before  +0x213984  48 8d 15 45 3e 27 00   lea rdx, [R0 table]
after   +0x213984  e8 80 29 b9 04 90 90   call +0x4DA6309; nop; nop
```

The code it calls redoes the `lea` before returning, so the game carries on as before
([how_the_exe_is_edited.md](how_the_exe_is_edited.md) has the full fix 15 code).

Fix 21 is the same idea on a `call`. The game opens a video with `call [MFCreateSourceReaderFromURL]` (`ff 15` and a
4-byte distance to the import, 6 bytes). That becomes `call mf21; nop` (`e8`, distance, `90`). mf21 makes the same
call itself, and if it fails for a path ending in `.WEBM`, it changes the end to `.WMV` and calls once more:

```
before  +0x16733  ff 15 ff 0a 3f 00   call [MFCreateSourceReaderFromURL]
after   +0x16733  e8 48 fe d8 04 90   call +0x4DA6580; nop
```

**9. Write and print the md5,** so you can check you got the same exe as the zip (fixes 1 to 21:
`c9980471e52b3415071b2f3870a64036`).


The tools are free Python modules: `pip install capstone keystone-engine unicorn pefile`. Only the tests and writing
new fixes need them; the patcher itself needs plain Python 3.