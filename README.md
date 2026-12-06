Just copy this cmd command

*py patch_2018_exe.py dmc1.exe dmc1_fixed.exe*

When putting it in your game folder make sure to rename it "dmc1.exe" instead of "dmc1_fixed"

patch_2018_exe.py is plain Python 3 with no extra modules. It reads your 2018 dmc1.exe into memory as a list of bytes, changes some of them, adds a few new parts, and writes the result to a new file. Nothing runs inside the game. This page goes through how it does that, starting with a 20-line example.

"Tutorial" Video
https://www.youtube.com/watch?v=8Pt61qweayE
