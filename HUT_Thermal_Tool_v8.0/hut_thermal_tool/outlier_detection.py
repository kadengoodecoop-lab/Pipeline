"""
Outlier detection and organization module.
Identifies sessions with low min values and organizes them into a subfolder.
"""
import shutil
from pathlib import Path
from typing import List, Tuple, Optional
import pandas as pd
import re


# Regex: 2025-10-23_22-23-11_results.csv
FILENAME_RE = re.compile(
    r'^\s*(\d{4})-(\d{2})-(\d{2})_(\d{2})-(\d{2})-(\d{2})_results\.csv$',
    re.IGNORECASE
)


def identify_outlier_sessions(
    minmax_csv: Path,
    threshold: float = 0.39,
    verbose: bool = True
) -> List[str]:
    """
    Identify sessions with min values at or below the threshold.
    
    Args:
        minmax_csv: Path to the min/max summary CSV file
        threshold: Min value threshold (default: 0.39)
        verbose: Print progress messages
    
    Returns:
        List of session timestamps (e.g., ['2025-10-23_22-23-11', ...])
    """
    if not minmax_csv.exists():
        if verbose:
            print(f"Warning: Min/max CSV not found: {minmax_csv}")
        return []
    
    # Read the min/max summary
    df = pd.read_csv(minmax_csv)
    
    # Find sessions where any side has min <= threshold
    outliers = df[df['min_val'] <= threshold]
    
    if outliers.empty:
        if verbose:
            print(f"✓ No outliers found (min values > {threshold})")
        return []
    
    # Extract unique session timestamps from datetime
    # Convert datetime strings back to timestamp format
    outlier_sessions = set()
    for dt_str in outliers['datetime'].unique():
        # Parse datetime and convert to timestamp format
        dt = pd.to_datetime(dt_str)
        timestamp = dt.strftime('%Y-%m-%d_%H-%M-%S')
        outlier_sessions.add(timestamp)
    
    if verbose:
        print(f"⚠ Found {len(outlier_sessions)} outlier session(s) with min ≤ {threshold}")
        for session in sorted(outlier_sessions):
            # Find the actual min value for this session
            session_data = outliers[pd.to_datetime(outliers['datetime']).dt.strftime('%Y-%m-%d_%H-%M-%S') == session]
            min_val = session_data['min_val'].min()
            print(f"  - {session} (min: {min_val:.3f})")
    
    return sorted(list(outlier_sessions))


def find_session_folders(
    input_dir: Path,
    session_timestamp: str,
    verbose: bool = True
) -> List[Path]:
    """
    Find all folders/files associated with a session timestamp.
    
    Args:
        input_dir: Input directory to search
        session_timestamp: Session timestamp (e.g., '2025-10-23_22-23-11')
        verbose: Print progress messages
    
    Returns:
        List of paths (folders or files) matching the session
    """
    matches = []
    
    # Search for folders/files starting with the timestamp
    for item in input_dir.iterdir():
        if item.name.startswith(session_timestamp):
            matches.append(item)
    
    return matches


def organize_outliers(
    input_dir: Path,
    outlier_sessions: List[str],
    outlier_subfolder: str = "_outliers",
    verbose: bool = True
) -> Tuple[int, int]:
    """
    Move outlier session folders to a subfolder.
    
    Args:
        input_dir: Input directory containing session folders
        outlier_sessions: List of session timestamps to move
        outlier_subfolder: Name of subfolder to create (default: '_outliers')
        verbose: Print progress messages
    
    Returns:
        Tuple of (folders_moved, folders_not_found)
    """
    if not outlier_sessions:
        return 0, 0
    
    input_dir = Path(input_dir)
    outlier_dir = input_dir / outlier_subfolder
    outlier_dir.mkdir(exist_ok=True)
    
    folders_moved = 0
    folders_not_found = 0
    
    if verbose:
        print(f"\nOrganizing outliers into: {outlier_dir}")
        print("-" * 70)
    
    for session in outlier_sessions:
        # Find all items matching this session
        matches = find_session_folders(input_dir, session, verbose=False)
        
        if not matches:
            if verbose:
                print(f"⚠ Session not found in input folder: {session}")
            folders_not_found += 1
            continue
        
        # Move each matching item
        for item in matches:
            # Skip if it's the outlier folder itself
            if item == outlier_dir:
                continue
            
            dest = outlier_dir / item.name
            
            # Handle name conflicts
            if dest.exists():
                counter = 1
                base_name = item.stem if item.is_file() else item.name
                suffix = item.suffix if item.is_file() else ""
                while dest.exists():
                    if item.is_file():
                        dest = outlier_dir / f"{base_name}_{counter}{suffix}"
                    else:
                        dest = outlier_dir / f"{base_name}_{counter}"
                    counter += 1
            
            # Move the item
            try:
                shutil.move(str(item), str(dest))
                if verbose:
                    print(f"  ✓ Moved: {item.name} → {outlier_subfolder}/{dest.name}")
                folders_moved += 1
            except Exception as e:
                if verbose:
                    print(f"  ✗ Failed to move {item.name}: {e}")
    
    if verbose:
        print(f"\n✓ Organized {folders_moved} item(s) into outlier folder")
        if folders_not_found > 0:
            print(f"⚠ {folders_not_found} session(s) not found in input folder")
    
    return folders_moved, folders_not_found


def detect_and_organize_outliers(
    minmax_csv: Path,
    input_dir: Path,
    threshold: float = 0.39,
    outlier_subfolder: str = "_outliers",
    verbose: bool = True
) -> dict:
    """
    Complete outlier detection and organization workflow.
    
    Args:
        minmax_csv: Path to the min/max summary CSV file
        input_dir: Input directory containing session folders
        threshold: Min value threshold (default: 0.39)
        outlier_subfolder: Name of subfolder to create (default: '_outliers')
        verbose: Print progress messages
    
    Returns:
        Dictionary with summary information
    """
    if verbose:
        print("\n" + "="*70)
        print("  OUTLIER DETECTION & ORGANIZATION")
        print("="*70)
        print(f"\nThreshold: min ≤ {threshold}")
        print(f"Outlier folder: {input_dir / outlier_subfolder}")
        print()
    
    # Step 1: Identify outliers
    outlier_sessions = identify_outlier_sessions(minmax_csv, threshold, verbose)
    
    if not outlier_sessions:
        if verbose:
            print("\n✓ No outliers to organize")
        return {
            'outliers_found': 0,
            'folders_moved': 0,
            'folders_not_found': 0,
            'outlier_sessions': []
        }
    
    # Step 2: Organize outliers
    folders_moved, folders_not_found = organize_outliers(
        input_dir, outlier_sessions, outlier_subfolder, verbose
    )
    
    if verbose:
        print("\n" + "="*70)
        print("  OUTLIER ORGANIZATION COMPLETE")
        print("="*70)
        print(f"\nSummary:")
        print(f"  - Outlier sessions identified: {len(outlier_sessions)}")
        print(f"  - Items moved to {outlier_subfolder}: {folders_moved}")
        if folders_not_found > 0:
            print(f"  - Sessions not found: {folders_not_found}")
        print(f"\nOutlier folder: {input_dir / outlier_subfolder}")
        print("\nYou can now review these sessions, remove bad data,")
        print("and reprocess by including the outlier folder in your input.")
        print()
    
    return {
        'outliers_found': len(outlier_sessions),
        'folders_moved': folders_moved,
        'folders_not_found': folders_not_found,
        'outlier_sessions': outlier_sessions,
        'outlier_dir': str(input_dir / outlier_subfolder)
    }


def get_all_session_folders(input_dir: Path, include_outliers: bool = True) -> List[Path]:
    """
    Get all session folders from input directory, optionally including outliers.
    
    Args:
        input_dir: Input directory
        include_outliers: Whether to include sessions in the _outliers subfolder
    
    Returns:
        List of all session folder paths
    """
    input_dir = Path(input_dir)
    folders = []
    
    # Get folders from main input directory
    for item in input_dir.iterdir():
        if item.is_dir() and not item.name.startswith('_'):
            folders.append(item)
    
    # Include outlier folder if requested
    if include_outliers:
        outlier_dir = input_dir / "_outliers"
        if outlier_dir.exists() and outlier_dir.is_dir():
            for item in outlier_dir.iterdir():
                if item.is_dir():
                    folders.append(item)
    
    return folders
