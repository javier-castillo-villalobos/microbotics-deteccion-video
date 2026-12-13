@echo off
rem Tarea 4 - Microbotics (Area Tecnica): webcam a 3 fps, como iría en la Luckfox
rem Autor: Javier Castillo Villalobos, diciembre 2026
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set "CONDA_ROOT="
if exist "%USERPROFILE%\anaconda3\Scripts\activate.bat" set "CONDA_ROOT=%USERPROFILE%\anaconda3"
if not defined CONDA_ROOT if exist "%USERPROFILE%\miniconda3\Scripts\activate.bat" set "CONDA_ROOT=%USERPROFILE%\miniconda3"
if not defined CONDA_ROOT if exist "C:\ProgramData\anaconda3\Scripts\activate.bat" set "CONDA_ROOT=C:\ProgramData\anaconda3"
if not defined CONDA_ROOT if exist "C:\ProgramData\miniconda3\Scripts\activate.bat" set "CONDA_ROOT=C:\ProgramData\miniconda3"
if not defined CONDA_ROOT (echo ERROR: no encuentro Anaconda. Instalalo desde anaconda.com & pause & exit /b 1)
call "%CONDA_ROOT%\Scripts\activate.bat" "%CONDA_ROOT%"
call conda activate tarea4
echo Webcam a 3 fps (como la Luckfox). Pulsa q en la ventana del video para salir.
python tarea4_tracking.py --fps 3 --trama
pause
