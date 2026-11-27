# Andai Saja — proyek lokal (karakter Roblox)

Proyek render animasi 3D "Andai Saja" (tema what-if, narasi 'kamu'), dikerjakan
**lokal** di mesin ini. Dibangun baru dari skrip, mengikuti panduan render 3D
dari Gemini (EEVEE untuk produksi rutin, render ke PNG sequence, frame dibagi
ke job paralel, test 15–30 frame dulu).

## Catatan keamanan

File `scene.blend` dari repo lama **tidak disalin dan tidak dibuka** di sini
(file .blend bisa menjalankan kode). Karakter dibangun baru dari skrip Python
(`assets/characters/roblox/build_roblox_character.py`), dan workflow ditulis
baru dari panduan Gemini — bukan salinan file repo lama.

## Struktur

```
andai-saja-lokal/
├── .github/workflows/render-shot.yml   # render paralel di GitHub Actions
├── assets/characters/roblox/           # karakter Roblox (skrip + .blend hasil build)
├── scripts/
│   ├── render_range.py                # render rentang frame, paksa 720x1280 30fps PNG
│   └── make_video.py                  # gabung PNG sequence -> MP4
├── shots/shot_01/                     # adegan pertama (assembly.blend)
└── renders/                           # hasil render lokal (tidak di-commit)
```

## Karakter

Gaya Roblox (kotak/blocky), dibuat dari nol: kepala kubus, torso kotak,
rambut hitam kotak, baju biru, celana biru gelap, sepatu putih, wajah
sederhana (dua mata titik + senyum kecil). Nama karakter belum ditentukan —
Afif yang menamai.

## Render lokal (test)

File `.blend` **tidak disimpan di repo** — digenerate dari skrip setiap kali
dibutuhkan (lokal maupun di GitHub Actions), jadi repo hanya berisi teks.

```bash
cd ~/workspace/andai-saja-lokal

# 1. Build karakter (sekali, atau tiap ada perubahan desain)
~/workspace/blender/blender-5.2.0-linux-x64/blender -b --python assets/characters/roblox/build_roblox_character.py

# 2. Build adegan (karakter + lantai + cahaya + kamera)
~/workspace/blender/blender-5.2.0-linux-x64/blender -b --python shots/shot_01/assembly.py

# 3. Test render 15 frame pertama, resolusi setengah (mesin ini lambat di EEVEE 720p)
RENDER_PCT=50 ~/workspace/blender/blender-5.2.0-linux-x64/blender -b shots/shot_01/assembly.blend \
  --python scripts/render_range.py -- shots/shot_01/assembly.blend 1 15 renders/test

# 4. Gabung jadi MP4
python3 scripts/make_video.py renders/test renders/test.mp4 30
```

Render penuh (300 frame = 10 detik) sebaiknya lewat GitHub Actions dengan
workflow di atas, karena EEVEE di mesin ini ~90 detik/frame pada 720x1280.

## Render di GitHub Actions

Tab **Actions → Render shot → Run workflow**. Isi frame awal/akhir, ukuran
chunk (mis. 50 frame per job → 6 job paralel untuk 300 frame), dan engine.
Hasil akhir ada di artifact `video-final`.
