# HUT Thermal Analysis Suite v8.0 - Quick Start Guide

## 🚀 Installation (2 Minutes)

### Step 1: Install Miniconda (if you don't have it)

1. Download Miniconda from: https://docs.conda.io/en/latest/miniconda.html
2. Run the installer
3. Accept defaults
4. Done!

### Step 2: Launch the App

1. Double-click **LAUNCH.bat**
2. First time? It will:
   - Create environment (30 seconds)
   - Install packages (2-3 minutes)
   - Launch app
3. Future launches are instant!

## 📊 Using the Processing Pipeline

### What It Does
Processes thermal video data to extract temperature contrasts and detect heat patterns.

### Quick Steps

1. **Switch to "Processing Pipeline" tab** (should be default)

2. **Select Folders:**
   - **Input Folder**: Where your raw thermal data is (ZIPs or folders)
   - **Output Folder**: Where CSV results go
   - **Plots Folder**: Where session graphs go
   - **MinMax Folder**: Where summary Excel files go
   
   💡 **Tip:** The app remembers your folders!

3. **Choose Mode:**
   - ☐ **Extract ZIPs first**: Check if you have nested ZIP files
   - ☐ **Reprocess**: Check if you're re-running on already processed data
   
   ⚠️ **Don't check both!** They're mutually exclusive.

4. **Set Options:**
   - ☑ **Generate plots**: Keep checked (you want to see graphs!)
   - ☑ **Reuse ROIs**: Keep checked (faster processing)
   - ☑ **Lenient markers**: Keep checked (more reliable)
   - **Frame rate**: 15.0 (default, don't change unless you know why)
   - **Parallel jobs**: 4-8 (more = faster, but needs more RAM)

5. **Outlier Detection:**
   - ☑ **Detect outliers**: Keep checked
   - **Threshold**: 0.39 (default works great)

6. **Click "▶ Start Processing"**

7. **Watch the log** - It shows you exactly what's happening!

8. **Done!** Results are in your output folders.

## 📈 Using Aggregate Trends

### What It Does
Combines multiple session results into summary statistics and trends.

### Quick Steps

1. **Switch to "Aggregate Trends" tab**

2. **Select Root Folder:**
   - Click "Browse"
   - Pick the folder containing all your session folders
   - Click "Scan"
   
   💡 **It finds folders with *_min_max.xlsx files automatically!**

3. **Select Sessions:**
   - Check/uncheck sessions you want to include
   - Or use "Select All" / "Clear"

4. **Choose Output:**
   - Click "Browse" next to "Output Folder"
   - Pick where you want the combined results

5. **Click "▶ Start Aggregation"**

6. **Done!** You get a master Excel file with all trends.

## 💡 Pro Tips

### For Best Results

1. **Folder Organization:**
   ```
   MyProject/
   ├── RawData/          ← Input Folder
   ├── ProcessedCSVs/    ← Output Folder
   ├── SessionPlots/     ← Plots Folder
   └── MinMaxSummary/    ← MinMax Folder
   ```

2. **Parallel Jobs:**
   - 4 jobs = 8GB RAM
   - 8 jobs = 16GB RAM
   - More jobs = faster, but don't overdo it!

3. **First Time Processing:**
   - Use Extract ZIPs mode
   - Let it generate plots
   - Check the log for any issues

4. **Reprocessing:**
   - Use Reprocess mode
   - Much faster (skips extraction)
   - Good for tweaking outlier threshold

### Troubleshooting

**"No valid .jpeg files found"**
→ Check your input folder has the right structure

**"Out of memory"**
→ Reduce parallel jobs to 1-2

**Processing is slow**
→ Make sure you're not running other heavy apps

**Can't find folders in Aggregate**
→ Make sure you ran Pipeline first!

## 🎯 Typical Workflow

1. **Day 1: First Processing**
   ```
   ✓ Extract ZIPs checked
   ✓ Set parallel jobs to 4-8
   ✓ Click Start
   ✓ Go grab coffee ☕
   ```

2. **Day 2: Aggregate Results**
   ```
   ✓ Switch to Aggregate tab
   ✓ Scan for sessions
   ✓ Select which ones to combine
   ✓ Generate master report
   ```

3. **Day 3: Re-analyze**
   ```
   ✓ Reprocess mode checked
   ✓ Tweak outlier threshold
   ✓ Much faster!
   ```

## 📞 Need Help?

Check the **Processing Log** in the app - it tells you exactly what went wrong!

## 🎉 You're Ready!

Just double-click LAUNCH.bat and start processing! The app guides you through everything.
