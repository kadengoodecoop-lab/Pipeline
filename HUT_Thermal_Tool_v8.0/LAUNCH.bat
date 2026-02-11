@echo off
REM HUT Thermal Analysis Suite v8.0 - Robust Launcher
setlocal enabledelayedexpansion

echo.
echo ========================================
echo  HUT Thermal Analysis Suite v8.0
echo  Easy Setup and Launch
echo ========================================
echo.

REM Check if conda is available
where conda >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Anaconda/Miniconda not found!
    echo.
    echo Please install Anaconda or Miniconda first:
    echo https://docs.conda.io/en/latest/miniconda.html
    echo.
    pause
    exit /b 1
)

echo Checking for environment...
echo.

REM Check if environment exists - simplified check
set ENV_EXISTS=0
for /f "tokens=*" %%i in ('conda env list') do (
    echo %%i | findstr /C:"hut_thermal" >nul
    if !ERRORLEVEL! EQU 0 set ENV_EXISTS=1
)

if !ENV_EXISTS! EQU 0 (
    echo Creating new environment...
    echo This takes 2-3 minutes the first time.
    echo.
    
    conda create -n hut_thermal python=3.12 -y
    if !ERRORLEVEL! NEQ 0 (
        echo ERROR during environment creation!
        pause
        exit /b 1
    )
    
    echo.
    echo Environment created! Installing packages...
    echo.
) else (
    echo ✓ Environment found!
    echo.
)

REM Activate environment
echo Activating environment...
call conda activate hut_thermal
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Could not activate environment!
    pause
    exit /b 1
)

echo ✓ Environment activated!
echo.

REM Check if packages are installed
python -c "import cv2" 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo Installing required packages...
    echo This may take a few minutes...
    echo.
    pip install opencv-contrib-python pandas matplotlib numpy tqdm openpyxl
    if %ERRORLEVEL% NEQ 0 (
        echo ERROR: Package installation failed!
        pause
        exit /b 1
    )
    echo.
    echo ✓ Packages installed!
    echo.
)

REM Launch the application
echo Launching HUT Thermal Analysis Suite...
echo.

python -m hut_thermal_tool.unified_gui
set LAUNCH_ERROR=%ERRORLEVEL%

REM Deactivate when done
call conda deactivate

if !LAUNCH_ERROR! NEQ 0 (
    echo.
    echo ERROR: Application failed to launch!
    echo.
    echo Troubleshooting:
    echo 1. Make sure you're in the HUT_Thermal_Tool_v8.0 folder
    echo 2. Check that all files are present
    echo 3. Try deleting the environment and running again:
    echo    conda env remove -n hut_thermal
    echo.
    pause
    exit /b 1
)

echo.
echo Application closed normally.
pause
