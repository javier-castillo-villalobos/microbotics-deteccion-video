@echo off
rem Tarea 4 - Microbotics (Area Tecnica): instala todo lo necesario (solo hace falta la primera vez)
rem Autor: Javier Castillo Villalobos, diciembre 2026
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set LOG=%~dp0instalar_log.txt
echo ============================================
echo  Tarea 4 - Instalacion (tarda 5-15 minutos)
echo ============================================
echo Inicio: %date% %time% > "%LOG%"

echo [1/4] Activando Anaconda...
set "CONDA_ROOT="
if exist "%USERPROFILE%\anaconda3\Scripts\activate.bat" set "CONDA_ROOT=%USERPROFILE%\anaconda3"
if not defined CONDA_ROOT if exist "%USERPROFILE%\miniconda3\Scripts\activate.bat" set "CONDA_ROOT=%USERPROFILE%\miniconda3"
if not defined CONDA_ROOT if exist "C:\ProgramData\anaconda3\Scripts\activate.bat" set "CONDA_ROOT=C:\ProgramData\anaconda3"
if not defined CONDA_ROOT if exist "C:\ProgramData\miniconda3\Scripts\activate.bat" set "CONDA_ROOT=C:\ProgramData\miniconda3"
if not defined CONDA_ROOT (echo ERROR: no encuentro Anaconda. Instalalo desde anaconda.com & pause & exit /b 1)
call "%CONDA_ROOT%\Scripts\activate.bat" "%CONDA_ROOT%" >> "%LOG%" 2>&1
if errorlevel 1 (echo ERROR activando Anaconda & pause & exit /b 1)

echo [2/4] Creando el entorno "tarea4" con Python 3.11...
call conda env list | findstr /C:"tarea4 " >nul
if errorlevel 1 (
    call conda create -n tarea4 python=3.11 -y >> "%LOG%" 2>&1
) else (
    echo El entorno ya existe, me lo salto. >> "%LOG%"
)
call conda activate tarea4 >> "%LOG%" 2>&1
if errorlevel 1 (echo ERROR activando el entorno & pause & exit /b 1)

echo [3/4] Instalando ultralytics y opencv (lo mas lento)...
python -m pip install --upgrade pip >> "%LOG%" 2>&1
python -m pip install ultralytics opencv-python >> "%LOG%" 2>&1
if errorlevel 1 (echo ERROR instalando librerias, mira instalar_log.txt & pause & exit /b 1)

echo [4/4] Comprobando la instalacion...
python -c "import ultralytics, cv2, postproceso; print('INSTALACION OK - ultralytics', ultralytics.__version__, '- opencv', cv2.__version__)" >> "%LOG%" 2>&1
python -c "import ultralytics, cv2, postproceso; print('INSTALACION OK - ultralytics', ultralytics.__version__, '- opencv', cv2.__version__)"
echo Fin: %date% %time% >> "%LOG%"
echo.
echo Listo. Ahora ejecuta 2_probar_sin_camara.bat
pause
