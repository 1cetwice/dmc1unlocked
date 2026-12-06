# Makes a fixed copy of the 2018 DMC1 HD dmc1.exe (md5 9eebaa6a..., TimeDateStamp 0x5AB4CAD1). 27 fixes:
#  1. per-frame draw buffers expanded (30000 -> 120000 points)
#  2. texture list expanded (256 -> 4096), moved to new section .tex2
#  3. lights per room raised (15 -> 45)
#  4. enemy add-on slots per room raised (32 -> 272), in new section .lim2
#  5. blended draw records per frame raised (128 -> 1024)
#  6. each enemy plays its own sounds (multiple enemy sound sets)
#  7. Shadow and Sin Scythe wall tables for all 32 enemy places (was 5)
#  8. several Nelos in one wave no longer crash
#  9. each Phantom / Mundus gets his own tail / hands
# 10. spare light when all lights are taken (no crash)
# 11. vertex ring starts over instead of overflowing (no crash)
# 12. enemy motion set only for kinds that have one (Phantom babies crash)
# 13. freed textures taken out of every texture list (no crash)
# 14. Mundus can be fought outside his rooms
# 15. Mundus's arena-only attacks swapped outside his rooms
# 16. draws with an empty texture slot skipped (no crash)
# 17. Mundus's hands follow his swapped attack
# 18. the table's listed enemies can devil trigger on any difficulty
# 19. videos play from the .webm files
# 20. enemy in the last enemy-list place no longer crashes Sin Scythes / Scissors
# 21. a video with no .webm file plays its .wmv file
# 22. the table can hold an enemy on Mundus and make enemies see Dante nearer (Mundus fights)
# 23. enemies the table marks in Mundus's fights don't stagger or get knocked down
# 24. the final-fight Nelo Angelo's own size left to the table (Mundus fights)
# 25. big enemies' attacks reach Dante (Mundus fights: Phantom swipes, Blood-Marionette fire, Sargasso bite)
# 26. Nelo Angelo's cape the right size when the table makes him bigger
# 27. a Shadow held up in Mundus's flight stands on the air (no endless drop)
# What each fix does and why: README.md. The new code's assembly: the test_*.py files, and for all fixes the
# fully commented version, previous/patch_2018_exe_full.py.
# usage: py patch_2018_exe.py <2018 dmc1.exe> <out.exe> [points]
import struct, hashlib, sys
src, dst = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 120000
POINTS = n
ntex = 4096
assert len(sys.argv) <= 4, 'usage: patch_2018_exe.py <2018 dmc1.exe> <out.exe> [points]'
assert 30000 <= n <= 1000000 and 256 <= ntex <= 65536, (n, ntex)
b = bytearray(open(src, 'rb').read())
assert hashlib.md5(b).hexdigest().startswith('9eebaa6a'), 'not the 2018 exe this was made for'
pe = struct.unpack_from('<I', b, 0x3C)[0]
assert struct.unpack_from('<I', b, pe + 8)[0] == 0x5AB4CAD1
OFF = lambda rva: rva - 0x1000 + 0x400   # .text address -> file offset

def expect(rva, hexbytes):
    o = OFF(rva); h = bytes.fromhex(hexbytes)
    assert bytes(b[o:o + len(h)]) == h, (hex(rva), b[o:o + len(h)].hex(), hexbytes)
    return o

def riprel(rva, target, ilen=7):
    o = OFF(rva)
    return rva + ilen + struct.unpack_from('<i', b, o + ilen - 4)[0] == target

def setrip(rva, target, ilen=7):
    struct.pack_into('<i', b, OFF(rva) + ilen - 4, target - (rva + ilen))

# 1. per-frame draw buffers expanded (30000 -> 120000 points)
R9 = [0x1ABDB, 0x1ABED, 0x1AC24, 0x1AC35, 0x1AC4D, 0x1AC62, 0x1AC7A, 0x1AC92]
R8 = [0x1ACA3]
for rva in R9 + R8:
    o = OFF(rva)
    op = b'\x41\xb9' if rva in R9 else b'\x41\xb8'
    assert bytes(b[o:o + 6]) == op + struct.pack('<I', 30000), (hex(rva), b[o:o + 6].hex())
    b[o + 2:o + 6] = struct.pack('<I', n)

# new sections
ns = struct.unpack_from('<H', b, pe + 6)[0]
so = struct.unpack_from('<H', b, pe + 20)[0]
opt = pe + 24
st = opt + so
assert ns == 8 and so == 0xF0
SA = struct.unpack_from('<I', b, opt + 32)[0]
pages = lambda size: (size + SA - 1) // SA * SA
def addsection(name, va, size):
    global ns
    hdr = st + 40 * ns
    assert hdr + 40 <= struct.unpack_from('<I', b, opt + 60)[0] and bytes(b[hdr:hdr + 40]) == bytes(40)
    assert va == struct.unpack_from('<I', b, opt + 56)[0], hex(va)
    b[hdr:hdr + 40] = struct.pack('<8sIIIIIIHHI', name, size, va, 0, 0, 0, 0, 0, 0, 0xC0000080)
    ns += 1
    struct.pack_into('<H', b, pe + 6, ns)
    struct.pack_into('<I', b, opt + 56, va + pages(size))
    struct.pack_into('<I', b, opt + 12, struct.unpack_from('<I', b, opt + 12)[0] + pages(size))

# 2. texture list expanded (256 -> 4096), moved to new section .tex2
last = st + 40 * (ns - 1)
lva, lvs = struct.unpack_from('<II', b, last + 8)
TEX = (lva + lvs + SA - 1) // SA * SA
assert TEX == 0x4D18000
addsection(b'.tex2', TEX, ntex * 16)
OLD = 0x1AF22D0
LEAS = {0x1909C: 0, 0x1E295: 8, 0x1E357: 0, 0x1E3C5: 0, 0x25E380: 0, 0x25E65F: 0, 0x25E926: 0, 0x25EB6E: 0}
for rva, add in LEAS.items():
    o = OFF(rva)
    assert b[o] in (0x48, 0x4C) and b[o + 1] == 0x8D and b[o + 2] & 0xC7 == 0x05, hex(rva)
    assert riprel(rva, OLD + add), hex(rva)
    setrip(rva, TEX + add)

# .lim2 layout
LIM = TEX + pages(ntex * 16)
SLSIZE = 0x1900
FIRST, TOP = 0x52, 0x7F
NSLOT = 272
NB = LIM
NB2 = NB + NSLOT * 8
DR, DRSIZE, NDR = NB2 + NSLOT * 8, 0x1F0, 1024
FLAG8 = DR + NDR * DRSIZE
AWAY14, MC14, SCR14, MDS14 = FLAG8 + 0x10, FLAG8 + 0x20, FLAG8 + 0x300, FLAG8 + 0x500
LIST18 = MDS14 + 0x100
HOLD22 = LIST18 + 0x20
KEEP23 = HOLD22 + 0x60
LIMSIZE = KEEP23 + 0x40 - LIM
assert DR % 16 == 0 and DRSIZE % 16 == 0
addsection(b'.lim2', LIM, LIMSIZE)
assert 0x70 + 0x30 * FIRST >= 0xFB0 and 0x70 + 0x30 * (TOP + 1) <= SLSIZE

# 3. lights per room raised (15 -> 45)
SLPTR = 0x60AF38
expect(0xA9DA, '488905'); assert riprel(0xA9DA, SLPTR)
expect(0xA9E1, '4805bf0f00004883e0f0')
struct.pack_into('<I', b, OFF(0xA9E1) + 2, SLSIZE + 0xF)
expect(0xAC87, '492bc0480500000002483d0000c002')
CMPS = [0x1279E6, 0x298521, 0x29A09F, 0x2D2902, 0x304ED4, 0x30ECA3, 0x32D8C4, 0x335E63, 0x33FB9F, 0x34849A,
        0x348567, 0x36EBE8, 0x37B83B, 0x387D80, 0x39DA37, 0x3AB7EA, 0x25FA77, 0x25FB25, 0x295662]
for rva in CMPS:
    o = OFF(rva)
    k = 1 if b[o + 1] == 0x41 else 0
    assert b[o] == 0x66 and b[o + 1 + k] == 0x83 and b[o + 2 + k] in (0xBA, 0xBD, 0xB8), hex(rva)
    assert struct.unpack_from('<I', b, o + 3 + k)[0] == 0xF9E and b[o + 7 + k] == 0x4F, hex(rva)
    b[o + 7 + k] = TOP
expect(0x25F120, 'b940000000'); b[OFF(0x25F121)] = FIRST
expect(0x25F135, 'b910000000'); b[OFF(0x25F136)] = 0x80 - FIRST
expect(0x25F143, '4805740c0000')
struct.pack_into('<I', b, OFF(0x25F143) + 2, 0x70 + 0x30 * FIRST + 4)

# 10. spare light when all lights are taken (no crash)
SPARE = [(0x25FB00, '83c8ffc3', [0x6A, TOP, 0x58]),
         (0x25FC0B, '83c8ffc3', [0x6A, TOP, 0x58]),
         (0x295713, '83c8ff8982701a0000', [0x6A, TOP, 0x58]),
         (0x298511, '83ceff', [0x6A, TOP, 0x5E]),
         (0x29A14D, '418bc18987701a0000', [0x6A, TOP, 0x58]),
         (0x127A6B, '83c8ff0f2805', [0x6A, TOP, 0x58]),
         (0x2D2991, '41c780e41d0000ffffffff', [0x41, 0xC7, 0x80, 0xE4, 0x1D, 0, 0, TOP, 0, 0, 0])]
assert TOP < 0x80
for rva, old, new in SPARE:
    o = expect(rva, old)
    b[o:o + len(new)] = bytes(new)

# 12. enemy motion set only for kinds that have one (Phantom babies crash)
MOTSITE = 0x247AB2
o = expect(MOTSITE, '394424407e1e' '488b9340050000' '448d4801')
assert MOTSITE + 6 + 0x1E == 0x247AD6
b[o:o + 13] = bytes.fromhex('488b9340050000' '4885d2' '7418' '90')

# 4. enemy add-on slots per room raised (32 -> 272), in new section .lim2
OS = 0x27D2550
expect(0x278109, '488d05'); assert riprel(0x278109, OS + 0x1F70); setrip(0x278109, NB)
expect(0x278099, 'b904000000488d05'); assert riprel(0x27809E, OS + 0x2588)
expect(0x2780A5, '8bd1')
b[OFF(0x278099):OFF(0x2780A7)] = bytes.fromhex('ba00000000' '488d0500000000' 'b104')
struct.pack_into('<I', b, OFF(0x278099) + 1, 2 * NSLOT // 8); setrip(0x27809E, NB)
for rd, wr in ((0x2788B4, 0x2788BC), (0x278A5D, 0x278A65)):
    expect(rd - 6, '8d8180000000')
    expect(rd, '488b84c2701b0000')
    expect(wr, '488984ca88250000')
    struct.pack_into('<i', b, OFF(rd) + 4, NB - OS - 0x400)
    struct.pack_into('<i', b, OFF(wr) + 4, NB2 - OS)
expect(0x2B6AB6, '488d35'); assert riprel(0x2B6AB6, OS + 0x2588); setrip(0x2B6AB6, NB2)

# 5. blended draw records per frame raised (128 -> 1024)
ODR = 0x1B43FE0
expect(0x1A50A, '41b800f80000488d0d'); assert riprel(0x1A510, ODR)
struct.pack_into('<I', b, OFF(0x1A50A) + 2, NDR * DRSIZE); setrip(0x1A510, DR)
expect(0x1D199, '488d3d'); assert riprel(0x1D199, ODR); setrip(0x1D199, DR)
expect(0x200AB, '488d05'); assert riprel(0x200AB, ODR); setrip(0x200AB, DR)
expect(0x1F9D6, '498d86'); assert struct.unpack_from('<I', b, OFF(0x1F9D6) + 3)[0] == ODR
struct.pack_into('<I', b, OFF(0x1F9D6) + 3, DR)

# 7. Shadow and Sin Scythe wall tables for all 32 enemy places (was 5)
ESPLACES = 32
for rva, ptr, each in ((0xA8E0, 0x60AD30, 0xA0), (0xA8F1, 0x60AEE0, 0x3C0)):
    expect(rva, '488905'); assert riprel(rva, ptr)
    o = expect(rva + 7, '4805')
    assert struct.unpack_from('<I', b, o + 2)[0] == 5 * each + 0xF and bytes(b[o + 6:o + 10]) == bytes.fromhex('4883e0f0')
    struct.pack_into('<I', b, o + 2, ESPLACES * each + 0xF)

# 6. each enemy plays its own sounds (multiple enemy sound sets)
SNDCALL, CAVE, CAVEEND = 0x3C32D4, 0x4062F0, 0x406400
CODE = bytes.fromhex(
    '4c8bb4283867890283f90975224d85f6741d498b168b12c1e20881fa0065656d750d448b85a06bcb044183f8207601c3'
    '4531d24531db4539c2735f4a8b84d5b06bcb0441ffc24885c074eb4c89fa4829c24881fa201d000072484c89fa482b90'
    '80010000760e440fb7485041c1e1064c39ca722e4d85db75bd488d942448010000b90a00000083f9047407483b024c0f'
    '44d84883c208e2eeeb9c4c89d84885c074450fb6501283fa1f773c440fb6480e83fa01770f8d0c1241d3e141f6c10474'
    '0383ca200fb69415dd63400085d274176bd218488d9415902f51000fb7ce483b4a0873034989d6b909000000c3')
SKT = CAVE + len(CODE)
assert SKT == 0x4063DD
SETS = 0x512F90
KINDSET = {0x00: 'eem00_0', 0x01: 'eem01_0', 0x07: 'eem00_0', 0x11: 'eem10_0', 0x12: 'eem10_0', 0x1E: 'eem1d_0',
           0x1B: 'er409_1', 0x1C: 'er409_1',
           0x20: 'eem001_0', 0x21: 'eem011_0'}
IB = struct.unpack_from('<Q', b, opt + 24)[0]
secs = [struct.unpack_from('<IIII', b, st + 40 * i + 8) for i in range(ns)]
def fo(rva):
    for vs, va, rs, ra in secs:
        if va <= rva < va + min(vs, rs): return rva - va + ra
names = {}
for i in range(0x11A):
    p = struct.unpack_from('<Q', b, fo(SETS + 24 * i))[0] - IB
    nm = bytes(b[fo(p):fo(p) + 16]).split(b'\0')[0].decode()
    names.setdefault(nm, i)
table = bytearray(0x22)
for k in range(0x22):
    nm = KINDSET.get(k, 'eem%02x_0' % k if k < 0x20 else None)
    if nm in names: table[k] = names[nm]
assert all(0x80 < x < 0x100 for x in table if x), table.hex()
assert table[0x14] == names['eem14_0'] and table[0x1B] == table[0x1C] == names['er409_1'] == 0x8E, table.hex()
assert sum(1 for x in table if x) == 29, table.hex()
expect(SNDCALL, '4c8bb42838678902')
th = st
assert bytes(b[th:th + 8]).rstrip(b'\0') == b'.text'
tvs, tva, trs, tra = struct.unpack_from('<IIII', b, th + 8)
assert (tvs, tva, trs) == (0x4052EE, 0x1000, 0x405400) and tva + trs == CAVEEND
assert bytes(b[OFF(tva + tvs):OFF(CAVEEND)]) == bytes(CAVEEND - tva - tvs)
assert SKT + len(table) <= CAVEEND
b[OFF(CAVE):OFF(CAVE) + len(CODE) + len(table)] = CODE + table
struct.pack_into('<I', b, th + 8, trs)
b[OFF(SNDCALL):OFF(SNDCALL) + 8] = b'\xe8' + struct.pack('<i', CAVE - (SNDCALL + 5)) + b'\x0f\x1f\x00'

# 8. several Nelos in one wave no longer crash
NELOCALL, C21CALL, MODELCALL = 0x247A43, 0x247A55, 0x2C508F
SUBNELO, SUB21, RELOC, NORELOC = 0x20F9C0, 0x243060, 0x2693E0, 0x269510
def calls(rva, target):
    o = OFF(rva)
    return b[o] == 0xE8 and rva + 5 + struct.unpack_from('<i', b, o + 1)[0] == target
expect(NELOCALL - 8, '4c8b4730488b5718'); assert calls(NELOCALL, SUBNELO)
expect(C21CALL - 4, '488b5718'); assert calls(C21CALL, SUB21)
expect(MODELCALL - 4, '48895140'); assert calls(MODELCALL, RELOC)
expect(RELOC, '4c8b4960'); expect(NORELOC, '488b4160')
FA = struct.unpack_from('<I', b, opt + 36)[0]
lvs, lva = struct.unpack_from('<II', b, st + 40 * (ns - 1) + 8)
CAVE8 = lva + pages(lvs)
assert CAVE8 == struct.unpack_from('<I', b, opt + 56)[0] == 0x4DA6000
rel = lambda end, target: struct.pack('<i', target - end)
code = bytearray()
here = lambda: CAVE8 + len(code)
def flagset(sub):
    code.extend(bytes.fromhex('66837c244400' '0f95c0'))
    code.extend(b'\x88\x05' + rel(here() + 6, FLAG8))
    code.extend(b'\xe9' + rel(here() + 5, sub))
NELO8 = here(); flagset(SUBNELO)
C218 = here(); flagset(SUB21)
MODEL8 = here()
code.extend(b'\x80\x3d' + rel(here() + 7, FLAG8) + b'\x00')
code.extend(b'\x74\x0c')
code.extend(b'\xc6\x05' + rel(here() + 7, FLAG8) + b'\x00')
code.extend(b'\xe9' + rel(here() + 5, NORELOC))
code.extend(b'\xe9' + rel(here() + 5, RELOC))
assert len(code) == 0x42

# 9. each Phantom / Mundus gets his own tail / hands
ES_N, ES_AT = 0x4CB6BA0, 0x4CB6BB0
PHSITE, TLSITE, MUSITE, HDSITE = 0xEE188, 0x159DF7, 0x214180, 0x2249F1
expect(PHSITE, '448b05118abc044585c074334c8d0d651ef1ff0f1f440000' '8bc1498b94c1b06bcb04807a12077409ffc1413bc872e9eb0e')
expect(TLSITE - 15, '440fb783a0170000' '4889831805000066413bf0732d4c8d0daccdb504' '8bc1498b14c140387212740cffc1410fb7c03bc872eaeb0e')
expect(MUSITE, '448b05192aaa044585c074250f1f40004863c1498b94c7b06bcb04807a121c7409ffc1413bc872e8eb07')
expect(HDSITE, '8bc7440fb783a01700004585c07434488d0da921a904488b11807a121b741dffc04883c108413bc07cec')
assert riprel(PHSITE, ES_N) and riprel(PHSITE + 12, 0) and riprel(TLSITE + 6, ES_AT) and riprel(MUSITE, ES_N)
assert riprel(HDSITE + 15, ES_AT)
CODE9 = bytes.fromhex(
    '4c8d0db79f25fb458b81a06bcb040fb78ba0170000ffc14439c1731489c8498b94c1b06bcb04807a1207741fffc1ebe7'
    '31c94439c1731989c8498b94c1b06bcb04807a12077404ffc1ebe7e9278134fbe9308134fb4c8d0d629f25fb4489c185'
    'c97417ffc989c8498b94c1b06bcb04807a120075eae9603d3bfbe9693d3bfb458b87a06bcb040fb78ba0170000ffc144'
    '39c1731489c8498b94c7b06bcb04807a121c741fffc1ebe731c94439c1731989c8498b94c7b06bcb04807a121c7404ff'
    'c1ebe7e9a0e046fbe9a2e046fb488d0dea9e25fb0fb783a017000085c07415ffc8488b94c1b06bcb04807a121b75ece9'
    'f7e847fbe9f9e847fb')
PH9 = here(); TL9, MU9, HD9 = PH9 + 0x55, PH9 + 0x7F, PH9 + 0xCD
assert PH9 == CAVE8 + 0x42 and len(CODE9) == 0xF9
code.extend(CODE9)

# 11. vertex ring starts over instead of overflowing (no crash)
RINGSITE, RINGBACK = 0x1D8AA, 0x1D8B8
expect(RINGSITE - 20, '488d05e36db101' '4c03f1')
assert riprel(RINGSITE - 20, 0x1B34680)
expect(RINGSITE, '488b0145396e10498d5e20498b16' '410f95c1')
expect(0x1D8F9, '458bc7'); expect(0x1DA6D, '410fafc7' '41014610')
while len(code) % 16: code.append(0xCC)
RING11 = here()
CODE11 = bytes.fromhex(
    '41b83000000085ed740641b8440000004539e073034589e04489c041f7e785d27518413b46147712410346107206413b46'
    '14761645896e10eb10418b461431d241f7f04189c745896e10488b0145396e10498d5e20498b16e9')
code.extend(CODE11 + rel(here() + len(CODE11) + 4, RINGBACK))
assert RING11 == CAVE8 + 0x140 and len(code) == 0x19D

# 13. freed textures taken out of every texture list (no crash)
FREESITE, SETSITE, NULLSITE, GROUPRET = 0x27FC0, 0x1E280, 0x190D3, 0x27CB0
OVR, OVRN, CACHE13, CACHEN, GROUPS, CLAMP = 0x1AF3650, 0xC0B2FC, 0x4CB4420, 0x27C11F8, 0x51F3F0, 0xC8B5E0
expect(FREESITE, '40574883ec30' '48c7442420feffffff')
expect(SETSITE, '33c0448bd1' '8b0dcd64b101')
expect(NULLSITE, '488b050625c700' '0fb6d0')
expect(0x191F8, '498bc0' '488b5c2448')
assert riprel(NULLSITE, CLAMP) and riprel(0x1E2BD, OVR) and riprel(0x1E2B7, OVRN, 6) and riprel(0x19079, OVR)
assert riprel(SETSITE + 5, 0x1B34758, 6) and riprel(0x1E295, TEX + 8) and riprel(0x25E53A, CACHE13)
assert riprel(0x25E522, CACHEN, 6) and riprel(0x27E65, GROUPS) and riprel(0x27C77, GROUPS) and calls(GROUPRET - 5, FREESITE)
while len(code) % 16: code.append(0xCC)
FREE13 = here()
CODE13 = bytes.fromhex(
    '535657488d05061b28fb483944241874424c8d15489277fb4c8d1d399277fb41b8080000004531c9e88b0000004981c2b005'
    '00004981c3b0050000e8780000004981c2b00500004981c3b0050000e8650000004c8d1556d4d4fc4c8d1dfb50e6fb41b810'
    '00000041b908000000e8460000004c8d15e71df7ff4c8d1d38e5d8fce8330000004c8d15f4e1f0ff4c8d1dc5afa1fd41b820'
    '00000041b918000000e814000000c74170ffffffff5f5e5b574883ec30e96e1d28fb31c0413b03733e89c2490fafd0498d3c'
    '124a390c0f752a41ff0b418b33490faff04c01d631d24c39c273d7488b1c1648891c1748c70416000000004883c208ebe5ff'
    'c0ebbdc3cccc'
    'f7c100c000c0750a31c04189cae9d37f27fbc3cccccccccccccccccccccccccc'
    '4d85c00f842f2f27fb488b051053eefbe9052e27fb')
SET13, NULL13 = FREE13 + 0x100, FREE13 + 0x120
assert FREE13 == CAVE8 + 0x1A0 and len(CODE13) == 0x135
code.extend(CODE13)

# 14. Mundus can be fought outside his rooms
INITSITE, TOPSITE, DISPSITE, ASSITE, AS2SITE = 0x2141B6, 0x213984, 0x220DF0, 0x28CBB0, 0x28CD20
SELF14, RTAB14, SESS14, C14, K98 = 0x27AF800, 0x4877D0, 0x60B148, 0x27D46D8, 0x4E2930
BODYCK, HANDCALLS = 0x217840, (0x226182, 0x22624F, 0x226465)
PULLS = [(0x215918, 'cx'), (0x215930, 'cz'), (0x215A48, 'cx'), (0x215A64, 'cz'), (0x215D51, 'cx'), (0x215D69, 'cz'),
         (0x215EA1, 'cx'), (0x215EB9, 'cz'), (0x216011, 'cx'), (0x216029, 'cz'), (0x216161, 'cx'), (0x216179, 'cz'),
         (0x2162C1, 'cx'), (0x2162D9, 'cz'), (0x216431, 'cx'), (0x216449, 'cz'), (0x216608, 'cx'), (0x216620, 'cz'),
         (0x216748, 'cx'), (0x216760, 'cz'), (0x2168CE, 'cx'), (0x2168E6, 'cz'), (0x216B1E, 'cx'), (0x216B36, 'cz'),
         (0x217291, 'bx'), (0x2172BA, 'bz'), (0x217708, 'cx'), (0x217720, 'cz')]
REDIRECT = [(0x213488, 'rip', C14 + 0x21 * 8),
            (0x2205AA, '498b9cc0', C14),
            (0x220879, '488b84c1', C14),
            (0x217B48, '4c8bb4c1', C14),
            (0x217D38, '488b9cc6', C14)]
expect(INITSITE, '48891d'); assert riprel(INITSITE, SELF14)
expect(INITSITE + 7, '66837b0e01')
expect(TOPSITE - 3, '0fb607' '488d15'); assert riprel(TOPSITE, RTAB14)
expect(TOPSITE + 7, '488bcf' 'ff14c2')
for site in (DISPSITE, ASSITE, AS2SITE):
    expect(site, '48895c2408')
expect(ASSITE + 0x18, '488d1d'); assert riprel(ASSITE + 0x18, C14)
expect(AS2SITE + 0x18, '488d1d'); assert riprel(AS2SITE + 0x18, C14)
for site in HANDCALLS:
    assert calls(site, BODYCK), hex(site)
for site, rk in PULLS:
    expect(site, 'f30f5905'); assert riprel(site, K98, 8), hex(site)
    load = bytes.fromhex('f30f10' + ('81' if rk[0] == 'c' else '85') + ('7001' if rk[1] == 'x' else '7801') + '0000')
    assert load in bytes(b[OFF(site) - 16:OFF(site)]), hex(site)
for rva, form, old in REDIRECT:
    if form == 'rip':
        expect(rva, '488b05'); assert riprel(rva, old)
    else:
        expect(rva, form + struct.pack('<I', old).hex())
while len(code) % 16: code.append(0xCC)
INIT14 = here()
CODE14 = bytes.fromhex(
    '48891d1995a0fd8b83700100008983f81b00008b83780100008983fc1b0000e814000000e9b4de46fb50e80900000058488d15b9146e'
    'fbc3488b05294e86fb4885c0741e83b8700200000475158b807402000083f808744683f809744183f80b743cc605c7edffff01488d05'
    'b0f0ffff488d15a9f2ffff48c700000000004889505848899080010000488d0db0edffff31d2488904d1ffc283fa4072f5c3c6058bed'
    'ffff00488d0d94edffff31d2488d0543e3a2fd488b04d0488904d1ffc283fa4072eac3803d64edffff00750a48895c2408e93daa47fb'
    'c3803d50edffff00750a48895c2408e9e9674efbc3803d3cedffff00750a48895c2408e945694efbc3803d28edffff007505e9511447'
    'fbc3f30f5c81f81b0000f30f590530c573fbf30f5881f81b0000c3f30f5c81fc1b0000f30f590517c573fbf30f5881fc1b0000c3f30f'
    '5c85f81b0000f30f5905fec473fbf30f5885f81b0000c3f30f5c85fc1b0000f30f5905e5c473fbf30f5885fc1b0000c3')
TOP14, FILL14, DISP14, AS14, AS214, ROCK14 = (INIT14 + 0x29, INIT14 + 0x38, INIT14 + 0xc5, INIT14 + 0xd9,
                                              INIT14 + 0xed, INIT14 + 0x101)
PX = {'cx': INIT14 + 0x110, 'cz': INIT14 + 0x129, 'bx': INIT14 + 0x142, 'bz': INIT14 + 0x15b}
assert INIT14 == CAVE8 + 0x2E0 and len(CODE14) == 0x174 and AWAY14 == 0x4DA5110 and MC14 == 0x4DA5120
assert SCR14 == 0x4DA5400 and MDS14 == 0x4DA5600
code.extend(CODE14)

# 15. Mundus's arena-only attacks swapped outside his rooms
while len(code) % 16: code.append(0xCC)
FILL15 = here()
CODE15 = bytes.fromhex(
    'e8b3feffff803da4ecffff007435803f01753066837f0e0075290fb6470183f8107320488d0d1a0000000fb604013a4701741088470166'
    'c747020000c7470400000000c3')
MAP15 = bytes([0, 1, 2, 3, 2, 14, 3, 14, 12, 13, 14, 12, 12, 13, 14, 14])
assert FILL15 == INIT14 + 0x180 and len(CODE15) == 0x44
code.extend(CODE15 + MAP15)
assert bytes(code[TOP14 - CAVE8:TOP14 - CAVE8 + 2]) == b'\x50\xe8' and struct.unpack_from('<i', code, TOP14 - CAVE8 + 2)[0] == FILL14 - (TOP14 + 6)
struct.pack_into('<i', code, TOP14 - CAVE8 + 2, FILL15 - (TOP14 + 6))

# 16. draws with an empty texture slot skipped (no crash)
TEXSITE = 0x22A5D
expect(TEXSITE, '498b4630' '488bd0' '8b4870' 'e814b8ffff')
assert calls(TEXSITE + 10, SETSITE)
while len(code) % 16: code.append(0xCC)
TEX16 = here()
CODE16 = bytes.fromhex('4d85f67414498b46304885c0740b4889c28b4870e9') + rel(TEX16 + 0x19, SETSITE) + b'\xc3'
assert TEX16 == FILL15 + 0x60 and len(CODE16) == 0x1A
code.extend(CODE16)

# 17. Mundus's hands follow his swapped attack
POSTSITE, SYSPTR = 0x213991, 0x5EAB88
assert POSTSITE == TOPSITE + 13
expect(POSTSITE, '4c8b0d'); assert riprel(POSTSITE, SYSPTR)
expect(POSTSITE + 7, '410fb681661e0000' '3c02')
assert code[FILL15 - CAVE8] == 0xE8 and code[FILL15 - CAVE8 + 5:FILL15 - CAVE8 + 7] == b'\x80\x3d'
while len(code) % 16: code.append(0xCC)
POST17 = here()
CODE17 = b'\xe8' + rel(POST17 + 5, FILL15 + 5) + b'\x4c\x8b\x0d' + rel(POST17 + 12, SYSPTR) + b'\xc3'
assert POST17 == TEX16 + 0x20 and len(CODE17) == 13
code.extend(CODE17)

# 18. the table's listed enemies can devil trigger on any difficulty
DIFF18 = [(0x181642, 27, 0x1816F9), (0x1D2BA0, 27, 0x1D2C89), (0x1E1E90, 27, 0x1E1F5A), (0x1F7520, 30, 0x1F75F7),
          (0x1FF7AD, 30, 0x1FF884)]
for site, n, end in DIFF18:
    if n == 27:
        expect(site, '0fb691661e0000' '8d42fc' 'a8f9' '0f85' + rel(site + 18, end).hex() + '80fa0a' '0f84' + rel(site + 27, end).hex())
    else:
        expect(site, '440fb681661e0000' '418d40fc' 'a8f9' '0f85' + rel(site + 20, end).hex() + '4180f80a' '0f84' + rel(site + 30, end).hex())
HPM18, HPF18 = 0x1D2C62, 0x1E1F4E
expect(HPM18, 'b900f00000' '0fb7430e' '6623c1' 'b900800000' '663bc1' 'b828230000' '7405' 'b8b80b0000' '668983a2170000')
expect(HPF18, 'b870170000' '668983a2170000')
while len(code) % 16: code.append(0xCC)
DT18 = here()
CODE18 = bytes.fromhex(
    '488b05914684fb0fb680661e000083e804a8f9750a3c067406b801000000c331c0483b1de8f1ffff741b483b1de7f1ffff7412483b1de6f1'
    'ffff7409483b1de5f1ffff7502ffc0c3e8d2ffffff85c075210fb7430e2500f000003d00800000b8282300007405b8b80b0000668983a217'
    '0000c3e8a7ffffff85c0750cb870170000668983a2170000c3')
IN18, HPMC18, HPFC18 = DT18 + 0x1F, DT18 + 0x48, DT18 + 0x73
assert DT18 == POST17 + 0x10 and len(CODE18) == 0x89 and LIST18 == 0x4DA5700
assert CODE18[0:3] == b'\x48\x8b\x05' and struct.unpack_from('<i', CODE18, 3)[0] == SYSPTR - (DT18 + 7)
for k in range(4):
    at = IN18 - DT18 + 2 + 9 * k
    assert CODE18[at:at + 3] == b'\x48\x3b\x1d' and struct.unpack_from('<i', CODE18, at + 3)[0] == LIST18 + 8 * k - (DT18 + at + 7)
assert CODE18[HPMC18 - DT18] == 0xE8 and CODE18[HPFC18 - DT18] == 0xE8
code.extend(CODE18)

# 21. (its code; the two calls are patched further down)
MFREADER = 0x407238
while len(code) % 16: code.append(0xCC)
MF21 = here()
CODE21 = bytes.fromhex(
    '5356574883ec204889cb4889d64c89c7ff15a20c66fb85c0794e4889d96683390074064883c102ebf4488d51f64839da72364c8b0249b9'
    '2e005700450042004d39c8752466837a084d751dc7420257004d00c74206560000004889d94889f24989f8ff15500c66fb4883c4205f5e'
    '5bc3')
assert MF21 == DT18 + 0x90 and len(CODE21) == 0x70
for at in (0x10, 0x62):
    assert CODE21[at:at + 2] == b'\xff\x15' and struct.unpack_from('<i', CODE21, at + 2)[0] == MFREADER - (MF21 + at + 6)
code.extend(CODE21)

# 22. (its code; the call is changed further down)
MOVESITE, MOVETAB = 0x244135, 0x488530
expect(MOVESITE - 7, '0fb64712' '488bcf')
expect(MOVESITE, '41ff94c4' + struct.pack('<I', MOVETAB).hex())
while len(code) % 16: code.append(0xCC)
HOLD22C = here()
CODE22 = bytes.fromhex(
    '4c8b0529f1ffff4939c87563488b1525f1ffff4885d27457f64208017451807a121b754b4c8b8a800100004d85c9743f440fb692a5170000'
    '41c1e206430f104411300f100df7f0ffff0f58c1660fd68160010000660fd681700100000f12c0f30f118168010000f30f118178010000'
    '4c8d05daf0ffff41b904000000493b087560f3410f104008f30f1089201a0000f30f59c8f30f1189201a0000f30f5981241a0000f30f11'
    '81241a0000'
    '4183780c00742f488b1180fa01750649895040eb2180fa02751c8079020075166683b9a2170000007e0c498b504080fa0175034889114983'
    'c01041ffc9759241ffa4c430854800')
assert HOLD22C == MF21 + 0x70 and len(CODE22) == 0xF2 and HOLD22 == 0x4DA5720
# 23. (in fix 22's code)
assert CODE22[0xAB:0xB0] == bytes.fromhex('4183780c00') and CODE22[0xBA:0xBE] == bytes.fromhex('49895040') and KEEP23 == HOLD22 + 0x60
for at, to in ((0, HOLD22), (0xC, HOLD22 + 8), (0x42, HOLD22 + 0x10), (0x6F, HOLD22 + 0x20)):
    assert struct.unpack_from('<i', CODE22, at + 3)[0] == to - (HOLD22C + at + 7)
assert CODE22[-8:] == bytes.fromhex('41ffa4c4') + struct.pack('<I', MOVETAB)
code.extend(CODE22)

# 25. (its code; the height tests, the fire breath's calls and the bite check's radius are changed further down)
ATK25, VSITE25, MISS25 = 0x4E950, 0x4EB5B, 0x4EB9A
while len(code) % 16: code.append(0xCC)
VERT25 = here()
CODE25 = bytes.fromhex(
    'f30f104704f30f104f084d85ed743b488d053af0ffffb9040000004c3b287522f30f105008ba0000803f660f6eda0f2fd37317f3410f1017'
    'f30f58c2f30f5ccaeb084883c010ffc975d131c0440f2fc87707410f2fc97701c3b801000000c3cc488d05e9efffff41ba04000000483b08'
    '740e4883c01041ffca75f2e9e0812afbf30f10480841ba0000803f66410f6ec20f2fc8734a0f57d20f2fca7642f30f5ec10fc6c0004883ec'
    '48410f1009f30f59c80f114c24304c8d4c2430410f10080f28d10f59c8660f3a0cca080f294c24204c8d442420e886812afb4883c448c3e9'
    '7c812afb')
FIRE25 = VERT25 + 0x60
assert VERT25 == HOLD22C + 0x100 and len(CODE25) == 0xE4 and CODE25[0x5F] == 0xCC
for at, to in ((0xF, HOLD22 + 0x20), (0x60, HOLD22 + 0x20)):
    assert CODE25[at:at + 3] == b'\x48\x8d\x05' and struct.unpack_from('<i', CODE25, at + 3)[0] == to - (VERT25 + at + 7)
for at in (0x7B, 0xD5, 0xDF):
    assert CODE25[at] in (0xE8, 0xE9) and struct.unpack_from('<i', CODE25, at + 1)[0] == ATK25 - (VERT25 + at + 5)
code.extend(CODE25)
while len(code) % 16: code.append(0xCC)
RAD25 = here()
CODE25B = bytes.fromhex(
    'f3410f105f2031c04d85f67419488d0d4cefffffba040000004c3b3174094883c110ffca75f3c38b510885d27ef881fa0000803f73f0f30f5e'
    '5908b801000000c3e8baffffff85c075030f57dbf30f104704f30f58c3f30f105708f30f5cd331c00f2fc877060f2fd17701c3b801000000c3'
    'e889fffffff30f58cbc3')
VERT25B, HOR25 = RAD25 + 0x41, RAD25 + 0x72
assert RAD25 == VERT25 + 0xF0 and len(CODE25B) == 0x7C
assert CODE25B[0xD:0x10] == b'\x48\x8d\x0d' and struct.unpack_from('<i', CODE25B, 0x10)[0] == HOLD22 + 0x20 - (RAD25 + 0x14)
for at in (0x41, 0x72):
    assert CODE25B[at] == 0xE8 and struct.unpack_from('<i', CODE25B, at + 1)[0] == RAD25 - (RAD25 + at + 5)
code.extend(CODE25B)

# 26. (its code; the four tests are changed further down)
MASK0 = 0x4E3FA0
while len(code) % 16: code.append(0xCC)
CAPE26 = here()
CODE26 = (b'\xa9\x40\x20\x00\x00' b'\x74\x07' b'\x0f\x28\x05' + rel(CAPE26 + 14, MASK0) + b'\xc3'
          + b'\x66\x41\xf7\x45\x08\x40\x20' b'\xc3'
          + b'\x66\xf7\x40\x08\x40\x20' b'\x48\x8b\x80\x80\x01\x00\x00' b'\xc3')
CAPE26B, CAPE26D = CAPE26 + 15, CAPE26 + 23
assert len(CODE26) == 37
code.extend(CODE26)

# 27. (its code; the floor step's miss is changed further down)
NOFLOOR = 0x4E3F70
while len(code) % 16: code.append(0xCC)
SHADOW27 = here()
CODE27 = (b'\x48\x3b\x1d' + rel(SHADOW27 + 7, HOLD22) + b'\x75\x11'
          b'\xf3\x0f\x10\xb3\x74\x01\x00\x00' b'\xf3\x0f\x11\xb3\xb8\x1b\x00\x00' b'\xc3'
          + b'\xf3\x0f\x10\x35' + rel(SHADOW27 + 0x1A + 8, NOFLOOR)
          + b'\xc7\x83\xb8\x1b\x00\x00\x00\x50\x43\xc7' b'\xc3')
assert len(CODE27) == 0x2D and CODE27[0x1A:0x1E] == b'\xf3\x0f\x10\x35'
code.extend(CODE27)
hdr = st + 40 * ns
assert hdr + 40 <= struct.unpack_from('<I', b, opt + 60)[0] and bytes(b[hdr:hdr + 40]) == bytes(40)
SECDIR = opt + 112 + 4 * 8
co, cs = struct.unpack_from('<II', b, SECDIR)
assert co == 0x60E200 and co + cs == len(b) and co % FA == 0
rsize = (len(code) + FA - 1) // FA * FA
cert = bytes(b[co:])
b[co:] = bytes(code) + bytes(rsize - len(code)) + cert
struct.pack_into('<II', b, SECDIR, co + rsize, cs)
assert rsize == 0xA00 and co == 0x60E200, '.text2 stays at file offset 0x60E200 (test_pairs.py), the certificate after it'
b[hdr:hdr + 40] = struct.pack('<8sIIIIIIHHI', b'.text2', len(code), CAVE8, rsize, co, 0, 0, 0, 0, 0x60000020)
ns += 1
struct.pack_into('<H', b, pe + 6, ns)
struct.pack_into('<I', b, opt + 56, CAVE8 + pages(len(code)))
struct.pack_into('<I', b, opt + 4, struct.unpack_from('<I', b, opt + 4)[0] + rsize)
for site, to in ((NELOCALL, NELO8), (C21CALL, C218), (MODELCALL, MODEL8)):
    b[OFF(site) + 1:OFF(site) + 5] = rel(site + 5, to)
for site, to, n in ((PHSITE, PH9, 12), (TLSITE, TL9, 13), (MUSITE, MU9, 12), (HDSITE, HD9, 15), (RINGSITE, RING11, 14),
                    (FREESITE, FREE13, 6), (SETSITE, SET13, 5), (NULLSITE, NULL13, 7), (INITSITE, INIT14, 7),
                    (DISPSITE, DISP14, 5), (ASSITE, AS14, 5), (AS2SITE, AS214, 5)):
    b[OFF(site):OFF(site) + n] = b'\xe9' + rel(site + 5, to) + b'\x90' * (n - 5)
for site, to, n in [(TOPSITE, TOP14, 7), (TEXSITE, TEX16, 15), (POSTSITE, POST17, 7)] + [(site, PX[rk], 8) for site, rk in PULLS]:
    b[OFF(site):OFF(site) + n] = b'\xe8' + rel(site + 5, to) + b'\x90' * (n - 5)
for site, n, end in DIFF18:
    b[OFF(site):OFF(site) + n] = b'\xe8' + rel(site + 5, DT18) + b'\x85\xc0' + b'\x0f\x84' + rel(site + 13, end) + b'\x90' * (n - 13)
for site, to, n in ((HPM18, HPMC18, 39), (HPF18, HPFC18, 12)):
    b[OFF(site):OFF(site) + n] = b'\xe8' + rel(site + 5, to) + b'\x90' * (n - 5)
for site in HANDCALLS:
    b[OFF(site) + 1:OFF(site) + 5] = rel(site + 5, ROCK14)
for rva, form, old in REDIRECT:
    if form == 'rip':
        setrip(rva, MC14 + old - C14)
    else:
        struct.pack_into('<I', b, OFF(rva) + 4, MC14 + old - C14)

# 19. videos play from the .webm files
RDOFF = lambda rva: rva - 0x407000 + 0x405800   # .rdata address -> file offset
EXT19 = 0x4DAD84
assert bytes(b[RDOFF(EXT19):RDOFF(EXT19) + 8]) == b'.WMV\0\0\0\0' and bytes(b[RDOFF(EXT19) - 8:RDOFF(EXT19)]) == b'.XMV\0\0\0\0'
assert riprel(0x8944, EXT19) and expect(0x895E, '4883f905') and riprel(0x15E07, EXT19)
b[RDOFF(EXT19):RDOFF(EXT19) + 8] = b'.WEBM\0\0\0'
VIDEOS19 = [(0x4E18A8, 'S0502SJ'), (0x4E18C8, 'S1101_2S'), (0x4E18E8, 'S0502S'), (0x4E1908, 'S15_1AS'), (0x4E1928, 'S15_1ASJ'),
            (0x4E1948, 'S15_1BS'), (0x4E1968, 'S15_1BSJ'), (0x4E1988, 'S15_2S'), (0x4E19A8, 'S15_2SJ'), (0x4E19C8, 'DEMO1'),
            (0x4E19E8, 'DEMO0'), (0x4E1A08, 'TITLEP'), (0x4E1A28, 'TITLE'), (0x4E1A48, 'S01_1'), (0x4E1A68, 'S01_1J'),
            (0x4E1A88, 'S0101_3'), (0x4E1AA8, 'S0101_3J'), (0x4E1AC8, 'S0502'), (0x4E1AE8, 'S0502J'), (0x4E1B08, 'S1401_2'),
            (0x4E1B28, 'S1101_2'), (0x4E1B48, 'S1402B_2'), (0x4E1B68, 'S1402B2J'), (0x4E1B88, 'S15_1AJ'), (0x4E1BA8, 'S1402B_4'),
            (0x4E1BC8, 'S15_1BJ'), (0x4E1BE8, 'S15_1A'), (0x4E1C08, 'S15_2J'), (0x4E1C28, 'S15_1B'), (0x4E1C48, 'S15_2')]
for rva, name in VIDEOS19:
    old = b'\\data\\dmc1\\VIDEO\\' + name.encode() + b'.WMV'
    new = old[:-4] + b'.WEBM'
    o = RDOFF(rva)
    room = len(old) + 1
    while room % 8 and b[o + room] == 0: room += 1
    assert rva % 8 == 0 and bytes(b[o:o + room]) == old + bytes(room - len(old)) and len(new) < room, (hex(rva), name)
    b[o:o + room] = new + bytes(room - len(new))
assert b.count(b'.WMV\0') == 0 and b.count(b'\\VIDEO\\') == 30

# 20. enemy in the last enemy-list place no longer crashes Sin Scythes / Scissors
SCAN20 = [(0x117084, 0x11709B, 0x11708D), (0x1229A1, 0x1229B4, 0x1229A4), (0x182571, 0x18257B, 0x182574),
          (0x18E2FE, 0x18E308, 0x18E301), (0x24C44F, 0x24C463, 0x24C455), (0x2EC7EE, 0x2EC7F8, 0x2EC7F1),
          (0x2FC99D, 0x2FC9A7, 0x2FC9A0)]
for site, rol, orr in SCAN20:
    reg = b[OFF(site) + 2]
    assert bytes(b[OFF(site):OFF(site) + 2]) == bytes.fromhex('4863') and reg in (0xC1, 0xC2), hex(site)
    expect(rol, 'd1' + ('c1' if reg == 0xC1 else 'c2'))
    assert b[OFF(orr)] in (0x48, 0x4C) and b[OFF(orr) + 1] == 0x0B and b[OFF(orr) + 2] & 0xC7 == 0xC0, hex(orr)
    b[OFF(site):OFF(site) + 3] = bytes([0x89, 0xC8 if reg == 0xC1 else 0xD0, 0x90])

# 21. a video with no .webm file plays its .wmv file
SITES21 = [(0x16733, 0x1672F, '488d4dc0'), (0x16AC3, 0x16ABF, '488d4d90')]
for site, lea, leahex in SITES21:
    expect(lea, leahex + 'ff15')
    assert riprel(site, MFREADER, 6) and expect(site - 6, '33d2') == OFF(site - 6)
    b[OFF(site):OFF(site) + 6] = b'\xe8' + rel(site + 5, MF21) + b'\x90'

# 22. the table can hold an enemy on Mundus and make enemies see Dante nearer (Mundus fights)
b[OFF(MOVESITE):OFF(MOVESITE) + 8] = b'\xe8' + rel(MOVESITE + 5, HOLD22C) + b'\x90' * 3

# 24. the final-fight Nelo Angelo's own size left to the table (Mundus fights)
NELO24, NEND24 = 0x200C44, 0x200C66
expect(NELO24 - 0x20, '836308bf' '80bbd41b000003' '7535')
expect(NELO24 - 2, '7522' '834b0840' + ''.join('c783%02x020000' % o + '0000a03f' for o in (0x10, 0x14, 0x18)))
CODE24 = bytes.fromhex('f6430920' '75' + '%02x' % (NEND24 - (NELO24 + 6)) + '834b0840' 'b80000a03f'
                       + ''.join('8983%02x020000' % o for o in (0x10, 0x14, 0x18)) + '90')
assert len(CODE24) == NEND24 - NELO24 == 34 and expect(NEND24, '488bcbe8')
b[OFF(NELO24):OFF(NEND24)] = CODE24

# 25. big enemies' attacks reach Dante (Mundus fights: Phantom swipes, Blood-Marionette fire, Sargasso bite)
expect(VSITE25, '440f2f4f04' '7738' 'f30f104708' '410f2fc1' '772d')
assert VSITE25 + 7 + 0x38 == MISS25 == VSITE25 + 18 + 0x2D
b[OFF(VSITE25):OFF(VSITE25) + 18] = b'\xe8' + rel(VSITE25 + 5, VERT25) + b'\x85\xc0\x75' + bytes([MISS25 - (VSITE25 + 9)]) + b'\x90' * 9
FIRES25 = (0x1DF691, 0x1DF6B7, 0x1DF6FF, 0x1DF725, 0x1DF76D, 0x1DF793, 0x1DF7D3, 0x1DF7F5)
for site in FIRES25:
    expect(site, 'e8' + rel(site + 5, ATK25).hex() + '85c0')
    b[OFF(site) + 1:OFF(site) + 5] = rel(site + 5, FIRE25)
VSITE25B, MISS25B, HSITE25 = 0x4E6FD, 0x4E73A, 0x4E72F
expect(VSITE25B, '0f2f4f04' '7737' 'f30f104708' '0f2fc1' '772d')
assert VSITE25B + 6 + 0x37 == MISS25B == VSITE25B + 16 + 0x2D
b[OFF(VSITE25B):OFF(VSITE25B) + 16] = b'\xe8' + rel(VSITE25B + 5, VERT25B) + b'\x85\xc0\x75' + bytes([MISS25B - (VSITE25B + 9)]) + b'\x90' * 7
expect(HSITE25 - 5, 'f30f104f0c' 'f3410f584f20' '0f2fc1')
b[OFF(HSITE25):OFF(HSITE25) + 6] = b'\xe8' + rel(HSITE25 + 5, HOR25) + b'\x90'

# 26. Nelo Angelo's cape the right size when the table makes him bigger
CSITE26, CJE26 = 0x20D204, 0x20D27C
expect(CSITE26 - 0x14, '8b4108')
expect(CSITE26, 'a840' '74' + '%02x' % (CJE26 - (CSITE26 + 4)) + '0f2805' + rel(CSITE26 + 11, MASK0).hex())
b[OFF(CSITE26):OFF(CSITE26) + 11] = (b'\xe8' + rel(CSITE26 + 5, CAPE26) + b'\x74' + bytes([CJE26 - (CSITE26 + 7)])
                                     + b'\x90' * 4)
for site, je in ((0x20D4A5, 0x20D50E), (0x20DBB4, 0x20DBE3)):
    expect(site, '41f6450840')
    assert b[OFF(je)] == 0x0F and b[OFF(je) + 1] == 0x84 or b[OFF(je)] == 0x74, hex(je)
    b[OFF(site):OFF(site) + 5] = b'\xe8' + rel(site + 5, CAPE26B)
DSITE26 = 0x20F612
expect(DSITE26, 'f6400840' '488b8080010000' '0f84')
b[OFF(DSITE26):OFF(DSITE26) + 11] = b'\xe8' + rel(DSITE26 + 5, CAPE26D) + b'\x90' * 6

# 27. a Shadow held up in Mundus's flight stands on the air (no endless drop)
FSITE27, FEND27 = 0x162236, 0x162250
expect(FSITE27, 'f30f1035' + rel(FSITE27 + 8, NOFLOOR).hex() + 'c783b81b00000050' '43c7' 'eb06')
expect(FSITE27 - 0x1A, 'e8')
expect(FSITE27 - 0x15, '4885c0' '7410' 'f30f10742434' 'f30f11b3b81b0000' 'eb1a')
b[OFF(FSITE27):OFF(FSITE27) + 20] = b'\xe8' + rel(FSITE27 + 5, SHADOW27) + b'\xeb' + bytes([FEND27 - (FSITE27 + 7)]) + b'\x90' * 13

open(dst, 'wb').write(b)
print(hashlib.md5(b).hexdigest(), dst)
DONE = ['per-frame draw buffers expanded (30000 -> %d points)' % POINTS, 'texture list expanded (256 -> %d)' % ntex,
        'lights per room raised (15 -> %d)' % (TOP - FIRST), 'enemy add-on slots per room raised (32 -> %d)' % NSLOT,
        'blended draw records per frame raised (128 -> %d)' % NDR, 'each enemy plays its own sounds (multiple enemy sound sets)',
        'Shadow and Sin Scythe wall tables for all %d enemy places (was 5)' % ESPLACES, 'several Nelos in one wave no longer crash',
        'each Phantom / Mundus gets his own tail / hands', 'spare light when all lights are taken (no crash)',
        'vertex ring starts over instead of overflowing (no crash)', 'enemy motion set only for kinds that have one (Phantom babies crash)',
        'freed textures taken out of every texture list (no crash)', 'Mundus can be fought outside his rooms',
        "Mundus's arena-only attacks swapped outside his rooms", 'draws with an empty texture slot skipped (no crash)',
        "Mundus's hands follow his swapped attack", "the table's listed enemies can devil trigger on any difficulty",
        'videos play from the .webm files', 'enemy in the last enemy-list place no longer crashes Sin Scythes / Scissors',
        'a video with no .webm file plays its .wmv file',
        'the table can hold an enemy on Mundus and make enemies see Dante nearer (Mundus fights)',
        "enemies the table marks in Mundus's fights don't stagger or get knocked down",
        "the final-fight Nelo Angelo's own size left to the table (Mundus fights)",
        "big enemies' attacks reach Dante (Mundus fights: Phantom swipes, Blood-Marionette fire, Sargasso bite)",
        "Nelo Angelo's cape the right size when the table makes him bigger",
        "a Shadow held up in Mundus's flight stands on the air (no endless drop)"]
for i, d in enumerate(DONE, 1):
    print('%2d. %s' % (i, d))
