@echo off
chcp 65001 >nul
setlocal

if not exist "bin" mkdir "bin"
g++ -std=c++17 src/main.cpp src/HotWordEngine.cpp -o bin/hotword_core.exe -O3
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] C++ compilation failed! Please check your code or g++ environment.
    pause
    exit /b 1
)
echo [SUCCESS] C++ core compilation completed.

set VENV_DIR=venv

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not detected. Please install Python first and add it to your system PATH.
    pause
    exit /b 1
)

if not exist "%VENV_DIR%" (
    echo [INFO] Creating virtual environment...
    python -m venv %VENV_DIR%
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [INFO] Existing virtual environment detected.
)

call %VENV_DIR%\Scripts\activate

echo [INFO] Upgrading pip...
python -m pip install --upgrade pip

echo [INFO] Installing dependencies...
pip install -r requirements.txt

if %errorlevel% neq 0 (
    echo [ERROR] Dependency installation failed. Please check the error message.
    pause
    exit /b 1
)

echo.
echo ==========================================
echo [SUCCESS] Environment setup completed!
echo ==========================================
echo.

streamlit run web_ui/app.py

pause