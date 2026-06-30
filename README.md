# Jin Clipper

AI Auto Clipper Desktop — temukan momen viral dari video panjang.
Render 100% lokal di laptop, tanpa upload ke cloud, tanpa watermark.

## Fitur

- Paste link YouTube → download otomatis (sampai 4 jam)
- Transkripsi audio pakai GPU (faster-whisper + CUDA)
- Deteksi momen viral otomatis (skor per segmen)
- Subtitle otomatis di-burn ke video
- Export klip format vertical 9:16 (TikTok/Reels/Shorts)

## Spek Minimum

| Komponen | Minimum | Recommended |
|----------|---------|-------------|
| RAM | 8 GB | 16 GB |
| CPU | i5 Gen 8 | i7 / Ryzen 7 |
| GPU | - (CPU mode) | NVIDIA (CUDA) |
| Storage | 10 GB | 20 GB |

## Setup (Windows)

### 1. Install dependencies

- [Python 3.10+](https://python.org) — centang "Add to PATH"
- [Node.js 18+](https://nodejs.org)
- [Rust](https://rustup.rs)
- [ffmpeg](https://www.gyan.dev/ffmpeg/builds/) — extract + tambah ke PATH

### 2. Clone & setup

```bat
git clone https://github.com/yourname/loka-clipper
cd loka-clipper
setup-windows.bat
```

### 3. Jalankan (dev mode)

```bat
npm install
npm run tauri dev
```

### 4. Build installer

```bat
npm run tauri build
```
Hasil installer ada di `src-tauri/target/release/bundle/`.

## Struktur Project

```
loka-clipper/
├── engine/               # Python core engine
│   ├── downloader.py     # YouTube download (yt-dlp)
│   ├── transcriber.py    # Whisper GPU transcribe
│   ├── viral_detector.py # Viral moment scoring
│   ├── clipper.py        # ffmpeg clipping + subtitle
│   ├── pipeline.py       # Orchestrator
│   └── requirements.txt
├── src/                  # React frontend
│   ├── App.jsx
│   ├── main.jsx
│   └── index.css
├── src-tauri/            # Rust backend
│   ├── src/main.rs
│   ├── Cargo.toml
│   └── tauri.conf.json
├── index.html
├── vite.config.js
├── package.json
└── setup-windows.bat
```

## CPU Mode (tanpa GPU)

Edit `engine/pipeline.py`, ubah `device="cuda"` ke `device="cpu"`.
Atau jalankan pipeline manual:

```bat
cd engine
python pipeline.py --url "https://youtube.com/watch?v=xxx" ^
  --work-dir ../work --output-dir ../output --device cpu
```

## Output

Klip hasil ada di folder `output/` dalam App Data:
`C:\Users\<nama>\AppData\Roaming\pro.jinclipper.desktop\output\`
