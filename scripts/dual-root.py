"""Select only a dedicated GPT partition. Run on a clean sheng v1.0.0 checkout."""
from pathlib import Path
import subprocess

ufs = Path(__file__).resolve().parents[1] / "drivers/ShengUfs"
rev = subprocess.check_output(["git", "-C", str(ufs), "rev-parse", "HEAD"], text=True).strip()
if rev != "d9cdb02ce0f9a601224612cbbc791dc71c101801":
    raise SystemExit("Review the new UFS driver before applying this change")

def replace(path, old, new):
    p = ufs / path
    text = p.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected {p} content")
    p.write_text(text.replace(old, new), encoding="utf-8")

replace("RootLayout.h", 'static const char wanted[] = "userdata";',
        'static const char wanted[] = "unixnu"; // Exact match only, including NUL.')
for msg in ["no userdata partition", "duplicate userdata partition", "userdata first block read"]:
    replace("RootLayout.h", msg, msg.replace("userdata", "unixnu"))
test = "tests/RootLayout.cpp"
replace(test, 'i<8;++i)entries[56+2*i]="userdata"[i]', 'i<6;++i)entries[56+2*i]="unixnu"[i]')
replace(test, '  expect([]{},true,0);', '''  expect([]{},true,0);
  // No fallback to Android. hostRead4k asserts on unexpected reads.
  expect([]{for(unsigned i=0;i<8;++i)entries[56+2*i]="userdata"[i];},false,0);
  expect([]{entries[56+12]='X';},false,0);
  expect([]{entries[57]=1;},false,0);
  // Android first, dedicated root second. Only the latter has a valid manifest.
  expect([]{
    memcpy(entries+128,entries,128);
    for(unsigned i=0;i<8;++i)entries[56+2*i]="userdata"[i];
    put64(entries+40,99);
    entries[128+16]=3;
    userdata=100;
    put64(entries+128+32,userdata);
  },true,0);''')
