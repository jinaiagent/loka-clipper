@echo off
REM ============================================
REM Jin Clipperper - Windows Setup Script
REM Installs Python deps, ffmpeg, CUDA support
REM ============================================

echo.
echo ====================================
echo   JIN CLIPPER - SETUP
echo ====================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python tidak ditemukan!
    echo Install Python 3.10+ dari https://python.org
    echo Pastikan centang "Add Python to PATH" saat install.
    pause
    exit /b 1
)
echo [OK] Python terdeteksi

REM Check ffmpeg
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo [WARN] ffmpeg tidak ditemukan di PATH
    echo Download dari https://www.gyan.dev/ffmpeg/builds/
    echo Extract dan tambahkan folder bin ke PATH.
    echo.
) else (
    echo [OK] ffmpeg terdeteksi
)

echo.
echo [1/2] Membuat virtual environment...
python -m venv engine\venv
call engine\venv\Scripts\activate.bat

echo.
echo [2/2] Install Python dependencies...
python -m pip install --upgrade pip

REM Install faster-whisper with CUDA support
echo Installing PyTorch with CUDA (untuk RTX 4060)...
pip install torch --index-url https://download.pytorch.org/whl/cu121

echo Installing engine requirements...
pip install -r engine\requirements.txt

echo.
echo ====================================
echo   SETUP SELESAI!
echo ====================================
echo.
echo Jalankan aplikasi dengan: npm run tauri dev
echo Atau build installer: npm run tauri build
echo.
pause
