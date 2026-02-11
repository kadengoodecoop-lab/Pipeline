"""
Excel Aggregation Tool - Combine daily min/max data into long-term trends
Reads multiple Excel files from daily folders and creates aggregate analysis
"""
import argparse
import sys
from pathlib import Path
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from typing import List, Optional
import re


def find_minmax_excel_files(root_dir: Path) -> List[Path]:
    """
    Recursively find all *_min_max.xlsx files in subdirectories.
    
    Args:
        root_dir: Root directory containing daily folders
    
    Returns:
        List of Path objects to Excel files
    """
    excel_files = []
    
    # Look for files matching pattern: *_min_max.xlsx
    for excel_file in root_dir.rglob("*_min_max.xlsx"):
        if excel_file.is_file():
            excel_files.append(excel_file)
    
    return sorted(excel_files)


def read_and_combine_excel_files(excel_files: List[Path], verbose: bool = True) -> pd.DataFrame:
    """
    Read all Excel files and combine into single DataFrame.
    
    Args:
        excel_files: List of Excel file paths
        verbose: Print progress messages
    
    Returns:
        Combined DataFrame with all data
    """
    all_data = []
    
    for excel_file in excel_files:
        try:
            # Read the min_max sheet
            df = pd.read_excel(excel_file, sheet_name='min_max')
            
            # Add source file info for tracking
            df['source_file'] = excel_file.name
            df['source_folder'] = excel_file.parent.name
            
            all_data.append(df)
            
            if verbose:
                print(f"✓ Read {len(df)} records from: {excel_file.parent.name}/{excel_file.name}")
        
        except Exception as e:
            if verbose:
                print(f"✗ Error reading {excel_file}: {e}")
            continue
    
    if not all_data:
        raise ValueError("No data could be read from Excel files")
    
    # Combine all DataFrames
    combined_df = pd.concat(all_data, ignore_index=True)
    
    # Parse datetime column
    combined_df['datetime'] = pd.to_datetime(combined_df['datetime'])
    
    # Sort by datetime
    combined_df.sort_values('datetime', inplace=True)
    
    if verbose:
        print(f"\n✓ Combined {len(combined_df)} total records from {len(excel_files)} files")
        print(f"  Date range: {combined_df['datetime'].min()} to {combined_df['datetime'].max()}")
    
    return combined_df


def create_aggregate_excel(df: pd.DataFrame, output_path: Path, verbose: bool = True):
    """
    Create aggregate Excel file with combined data and summary statistics.
    
    Args:
        df: Combined DataFrame
        output_path: Output Excel file path
        verbose: Print progress messages
    """
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Sheet 1: All combined data
        df_output = df.copy()
        df_output['datetime'] = df_output['datetime'].dt.strftime('%Y-%m-%d %H:%M:%S')
        df_output.to_excel(writer, sheet_name='All_Data', index=False)
        
        # Sheet 2: Daily summaries by position
        daily_summary = df.groupby([df['datetime'].dt.date, 'side']).agg({
            'min_val': ['min', 'mean', 'std'],
            'max_val': ['max', 'mean', 'std']
        }).reset_index()
        daily_summary.columns = ['date', 'side', 'min_lowest', 'min_average', 'min_std',
                                 'max_highest', 'max_average', 'max_std']
        daily_summary.to_excel(writer, sheet_name='Daily_Summary', index=False)
        
        # Sheet 3: Weekly summaries by position
        df_weekly = df.copy()
        df_weekly['week'] = df_weekly['datetime'].dt.to_period('W')
        weekly_summary = df_weekly.groupby(['week', 'side']).agg({
            'min_val': ['min', 'mean', 'std', 'count'],
            'max_val': ['max', 'mean', 'std']
        }).reset_index()
        weekly_summary.columns = ['week', 'side', 'min_lowest', 'min_average', 'min_std', 'session_count',
                                  'max_highest', 'max_average', 'max_std']
        weekly_summary['week'] = weekly_summary['week'].astype(str)
        weekly_summary.to_excel(writer, sheet_name='Weekly_Summary', index=False)
        
        # Sheet 4: Overall statistics by position
        overall_stats = df.groupby('side').agg({
            'min_val': ['min', 'max', 'mean', 'median', 'std'],
            'max_val': ['min', 'max', 'mean', 'median', 'std']
        }).reset_index()
        overall_stats.columns = ['side', 
                                'min_lowest', 'min_highest', 'min_average', 'min_median', 'min_std',
                                'max_lowest', 'max_highest', 'max_average', 'max_median', 'max_std']
        overall_stats.to_excel(writer, sheet_name='Overall_Stats', index=False)
    
    if verbose:
        print(f"\n✓ Created aggregate Excel: {output_path}")
        print(f"  Sheets: All_Data, Daily_Summary, Weekly_Summary, Overall_Stats")


def create_trend_plots(df: pd.DataFrame, output_dir: Path, base_name: str, verbose: bool = True):
    """
    Create trend plots matching the EXACT style of contrast_minmax plots.
    Uses scatter plots with 'o' for min and 'x' for max, y-axis starts at 0.
    
    Args:
        df: Combined DataFrame
        output_dir: Directory to save plots
        base_name: Base name for plot files
        verbose: Print progress messages
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Date formatting
    date_formatter = mdates.DateFormatter('%Y-%m-%d')
    
    # Helper function for y-limits (always start at 0)
    def auto_ylim_start_at_zero(data_min, data_max):
        """Return (0, ymax_with_padding). Always starts at 0."""
        ymax = float(max(data_min.max(), data_max.max()))
        pad = max(0.05, 0.1 * ymax) if ymax > 0 else 0.05
        return (0.0, ymax + pad)
    
    # Plot 1: Left position
    left_data = df[df['side'] == 'left'].copy()
    if not left_data.empty:
        plt.figure()
        plt.scatter(left_data['datetime'], left_data['min_val'], 
                   marker='o', label='left min', s=50)
        plt.scatter(left_data['datetime'], left_data['max_val'], 
                   marker='x', label='left max', s=50)
        plt.title(f'{base_name} - Left min/max over time')
        plt.xlabel('Datetime')
        plt.ylabel('Contrast')
        plt.ylim(auto_ylim_start_at_zero(left_data['min_val'], left_data['max_val']))
        plt.grid()
        plt.legend()
        plt.gca().xaxis.set_major_formatter(date_formatter)
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(output_dir / f'{base_name}_left_min_max.png')
        plt.close()
    
    # Plot 2: Center position
    center_data = df[df['side'] == 'center'].copy()
    if not center_data.empty:
        plt.figure()
        plt.scatter(center_data['datetime'], center_data['min_val'], 
                   marker='o', label='center min', s=50)
        plt.scatter(center_data['datetime'], center_data['max_val'], 
                   marker='x', label='center max', s=50)
        plt.title(f'{base_name} - Center min/max over time')
        plt.xlabel('Datetime')
        plt.ylabel('Contrast')
        plt.ylim(auto_ylim_start_at_zero(center_data['min_val'], center_data['max_val']))
        plt.grid()
        plt.legend()
        plt.gca().xaxis.set_major_formatter(date_formatter)
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(output_dir / f'{base_name}_center_min_max.png')
        plt.close()
    
    # Plot 3: Right position
    right_data = df[df['side'] == 'right'].copy()
    if not right_data.empty:
        plt.figure()
        plt.scatter(right_data['datetime'], right_data['min_val'], 
                   marker='o', label='right min', s=50)
        plt.scatter(right_data['datetime'], right_data['max_val'], 
                   marker='x', label='right max', s=50)
        plt.title(f'{base_name} - Right min/max over time')
        plt.xlabel('Datetime')
        plt.ylabel('Contrast')
        plt.ylim(auto_ylim_start_at_zero(right_data['min_val'], right_data['max_val']))
        plt.grid()
        plt.legend()
        plt.gca().xaxis.set_major_formatter(date_formatter)
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(output_dir / f'{base_name}_right_min_max.png')
        plt.close()
    
    # Plot 4: Combined (all positions)
    plt.figure()
    for side, color in [('left', 'r'), ('center', 'g'), ('right', 'b')]:
        side_data = df[df['side'] == side].copy()
        if not side_data.empty:
            plt.scatter(side_data['datetime'], side_data['min_val'], 
                       marker='o', c=color, label=f'{side} min', s=50)
            plt.scatter(side_data['datetime'], side_data['max_val'], 
                       marker='x', c=color, label=f'{side} max', s=50)
    
    plt.title(f'{base_name} - Modulation min/max over time')
    plt.xlabel('Datetime')
    plt.ylabel('Contrast')
    plt.ylim(auto_ylim_start_at_zero(df['min_val'], df['max_val']))
    plt.legend()
    plt.gca().xaxis.set_major_formatter(date_formatter)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.grid()
    plt.savefig(output_dir / f'{base_name}_combined_min_max.png')
    plt.close()
    
    if verbose:
        print(f"\n✓ Created trend plots:")
        print(f"  - {base_name}_left_min_max.png")
        print(f"  - {base_name}_center_min_max.png")
        print(f"  - {base_name}_right_min_max.png")
        print(f"  - {base_name}_combined_min_max.png")




def aggregate_selected_folders(
    data_root: Path,
    selected_folders: List[str],
    output_dir: Path,
    output_name: str = "aggregate_trends",
    verbose: bool = True
) -> Optional[Path]:
    """
    Aggregate data from specific selected folders only.
    
    Args:
        data_root: Root directory containing the folders
        selected_folders: List of folder names to aggregate
        output_dir: Where to save aggregate results
        output_name: Base name for output files
        verbose: Print progress messages
    
    Returns:
        Path to aggregate Excel file, or None if no data found
    """
    data_root = Path(data_root).resolve()
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if verbose:
        print("\n" + "="*70)
        print("  AGGREGATING SELECTED FOLDERS")
        print("="*70)
        print(f"\nData root: {data_root}")
        print(f"Selected folders: {len(selected_folders)}")
    
    # Find Excel files only in selected folders
    excel_files = []
    for folder_name in selected_folders:
        folder_path = data_root / folder_name
        if folder_path.exists() and folder_path.is_dir():
            folder_excels = list(folder_path.glob("*_min_max.xlsx"))
            excel_files.extend(folder_excels)
            if verbose:
                print(f"  • {folder_name}: {len(folder_excels)} Excel file(s)")
    
    if not excel_files:
        print(f"\n✗ No *_min_max.xlsx files found in selected folders")
        return None
    
    if verbose:
        print(f"\n✓ Found {len(excel_files)} Excel file(s) total")
    
    # Combine data
    combined_df = read_and_combine_excel_files(excel_files, verbose=verbose)
    
    # Create aggregate Excel
    excel_path = output_dir / f"{output_name}.xlsx"
    create_aggregate_excel(combined_df, excel_path, verbose=verbose)
    
    # Create trend plots (matching thermal processing style)
    create_trend_plots(combined_df, output_dir, output_name, verbose=verbose)
    
    # Save CSV for easy access
    csv_path = output_dir / f"{output_name}.csv"
    combined_df_output = combined_df.copy()
    combined_df_output['datetime'] = combined_df_output['datetime'].dt.strftime('%Y-%m-%d %H:%M:%S')
    combined_df_output.to_csv(csv_path, index=False)
    
    if verbose:
        print("\n" + "="*70)
        print("  AGGREGATION COMPLETE")
        print("="*70)
        print(f"\nResults saved to: {output_dir}")
        print(f"  - {excel_path.name} (Excel workbook)")
        print(f"  - {csv_path.name} (CSV data)")
        print(f"  - 4 trend plots (left, center, right, combined)")
        print(f"\nTotal sessions: {len(combined_df)}")
        print(f"Folders combined: {len(selected_folders)}")
        date_range = f"{combined_df['datetime'].min()} to {combined_df['datetime'].max()}"
        print(f"Date range: {date_range}")
    
    return excel_path


def aggregate_daily_data(
    data_root: Path,
    output_dir: Path,
    output_name: str = "aggregate_trends",
    verbose: bool = True
) -> Optional[Path]:
    """
    Main aggregation function: find, combine, and analyze daily min/max data.
    
    Args:
        data_root: Root directory containing daily folders
        output_dir: Where to save aggregate results
        output_name: Base name for output files
        verbose: Print progress messages
    
    Returns:
        Path to aggregate Excel file, or None if no data found
    """
    data_root = Path(data_root).resolve()
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if verbose:
        print("\n" + "="*70)
        print("  DAILY DATA AGGREGATION & TREND ANALYSIS")
        print("="*70)
        print(f"\nSearching for Excel files in: {data_root}")
    
    # Find all Excel files
    excel_files = find_minmax_excel_files(data_root)
    
    if not excel_files:
        print(f"\n✗ No *_min_max.xlsx files found in {data_root}")
        return None
    
    if verbose:
        print(f"\n✓ Found {len(excel_files)} Excel file(s)")
    
    # Combine data
    combined_df = read_and_combine_excel_files(excel_files, verbose=verbose)
    
    # Create aggregate Excel
    excel_path = output_dir / f"{output_name}.xlsx"
    create_aggregate_excel(combined_df, excel_path, verbose=verbose)
    
    # Create trend plots
    plots_dir = output_dir / f"{output_name}_plots"
    create_trend_plots(combined_df, plots_dir, output_name, verbose=verbose)
    
    # Save CSV for easy access
    csv_path = output_dir / f"{output_name}.csv"
    combined_df['datetime'] = combined_df['datetime'].dt.strftime('%Y-%m-%d %H:%M:%S')
    combined_df.to_csv(csv_path, index=False)
    
    if verbose:
        print("\n" + "="*70)
        print("  AGGREGATION COMPLETE")
        print("="*70)
        print(f"\nResults saved to: {output_dir}")
        print(f"  - {excel_path.name} (Excel workbook with 4 sheets)")
        print(f"  - {csv_path.name} (Combined CSV data)")
        print(f"  - {plots_dir.name}/ (4 trend plots)")
        print(f"\nTotal sessions analyzed: {len(combined_df)}")
        print(f"Date range: {combined_df['datetime'].min()} to {combined_df['datetime'].max()}")
    
    return excel_path


def main():
    """Command-line interface for aggregation tool"""
    parser = argparse.ArgumentParser(
        description='Aggregate daily min/max Excel files into long-term trend analysis',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    parser.add_argument('--data-root', required=True, type=Path,
                       help='Root folder containing daily subfolders with Excel files')
    parser.add_argument('--output-dir', required=True, type=Path,
                       help='Where to save aggregate results')
    parser.add_argument('--output-name', type=str, default='aggregate_trends',
                       help='Base name for output files')
    parser.add_argument('--quiet', action='store_true',
                       help='Minimal console output')
    
    args = parser.parse_args()
    
    try:
        aggregate_daily_data(
            data_root=args.data_root,
            output_dir=args.output_dir,
            output_name=args.output_name,
            verbose=not args.quiet
        )
        return 0
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
