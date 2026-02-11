# Manual Setup Instructions (Backup Method)

If LAUNCH.bat has any issues, you can set up manually in 3 simple steps:

## Step 1: Open Anaconda Prompt

Find "Anaconda Prompt" in your Start menu and open it.

## Step 2: Run These Commands

Copy and paste these commands one at a time:

```bash
# Create environment
conda create -n hut_thermal python=3.12 -y

# Activate it
conda activate hut_thermal

# Install packages
pip install opencv-contrib-python pandas matplotlib numpy tqdm openpyxl
```

## Step 3: Launch the App

Every time you want to use the app:

```bash
# Navigate to the tool folder (change the path to where you extracted it)
cd C:\Path\To\HUT_Thermal_Tool_v8.0

# Activate environment
conda activate hut_thermal

# Launch app
python -m hut_thermal_tool.unified_gui
```

## Even Simpler: Create Your Own Launcher

Create a file called `my_launcher.bat` with this content:

```batch
@echo off
call conda activate hut_thermal
python -m hut_thermal_tool.unified_gui
pause
```

Then just double-click `my_launcher.bat` to launch!

## Troubleshooting

**"conda: command not found"**
- Restart your computer after installing Anaconda
- Make sure you installed Anaconda/Miniconda
- Check that conda is in your PATH

**"No module named 'cv2'"**
- Run: `pip install opencv-contrib-python`

**"No module named 'pandas'"**
- Run: `pip install pandas matplotlib numpy tqdm openpyxl`

**"No module named 'hut_thermal_tool'"**
- Make sure you're in the HUT_Thermal_Tool_v8.0 folder
- Check that the `hut_thermal_tool` subfolder exists

## Quick Test

To verify everything is installed:

```bash
conda activate hut_thermal
python -c "import cv2, pandas, matplotlib, numpy, tqdm, openpyxl; print('All packages installed!')"
```

If you see "All packages installed!" you're good to go!
