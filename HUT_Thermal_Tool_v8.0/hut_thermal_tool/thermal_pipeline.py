"""
Integrated thermal data processing pipeline.
Handles: Extraction -> Renaming -> Processing -> Analysis -> Outlier Detection
"""
import argparse
import tempfile
from pathlib import Path
from .extractor import extract_flatten_zips
from .renamer import rename_media_folder
from .contrast_proc import process_sessions_directory
from .contrast_minmax import summarize_minmax
from .outlier_detection import detect_and_organize_outliers


def run_pipeline(
    download_dir: Path,
    output_dir: Path,
    plots_dir: Path,
    minmax_dir: Path,
    *,
    extract_zips: bool = True,
    skip_rename: bool = False,
    frame_rate: float = 15.0,
    image_sequence: bool = False,
    plot_contrast: bool = True,
    jobs: int = 1,
    reuse_rois: bool = True,
    dark_thresh: float = 20.0,
    time_window: tuple = (2.0, 7.0),
    session_length: tuple = (4.0, 15.0),
    chessboard: tuple = (7, 6),
    roi_scale: float = 0.40,
    lenient_markers: bool = True,
    detect_outliers: bool = True,
    outlier_threshold: float = 0.39,
    verbose: bool = True
):
    """
    Execute the complete thermal data processing pipeline.
    
    Pipeline stages:
    1. Extract nested zips (if extract_zips=True)
    2. Rename media files to timestamps (if skip_rename=False)
    3. Process each session (compute contrast)
    4. Generate min/max summary with plots
    5. Detect and organize outliers (if detect_outliers=True)
    
    Args:
        download_dir: Input folder with SmartHQ bulk media
        output_dir: Output folder for CSVs and logs
        plots_dir: Folder for per-session time-series plots
        minmax_dir: Folder for min/max analysis outputs
        extract_zips: Whether to extract nested zips first
        skip_rename: Skip the rename stage (useful for reprocessing already-renamed data)
        frame_rate: Video frame rate
        image_sequence: Process as image sequence vs video
        plot_contrast: Generate per-session plots
        jobs: Number of parallel workers
        reuse_rois: Reuse saved ROIs if available
        dark_thresh: Threshold for dark frame detection
        time_window: (start, time) time window in seconds for analysis
        session_length: (min, max) valid session length in seconds
        chessboard: (width, height) of chessboard pattern
        roi_scale: Scale factor for ROI size
        lenient_markers: Allow fallback if markers not detected
        detect_outliers: Whether to detect and organize outlier sessions
        outlier_threshold: Min value threshold for outlier detection (default: 0.39)
        verbose: Print progress messages
    """
    # Ensure paths
    download_dir = download_dir.expanduser().resolve()
    output_dir = output_dir.expanduser().resolve()
    plots_dir = plots_dir.expanduser().resolve()
    minmax_dir = minmax_dir.expanduser().resolve()
    
    # Enforce mutual exclusivity: skip_rename overrides extract_zips
    if skip_rename:
        extract_zips = False
    
    output_dir.mkdir(parents=True, exist_ok=True)
    plots_dir.mkdir(parents=True, exist_ok=True)
    minmax_dir.mkdir(parents=True, exist_ok=True)
    
    # Calculate active stages for numbering
    active_stages = []
    if extract_zips:
        active_stages.append('extract')
    if not skip_rename:
        active_stages.append('rename')
    active_stages.extend(['process', 'minmax'])
    if detect_outliers:
        active_stages.append('outliers')
    total_stages = len(active_stages)
    
    if verbose:
        print("\n" + "="*70)
        print("  HUT THERMAL PIPELINE - Perfected Edition")
        print("="*70)
        print(f"\nInput:  {download_dir}")
        print(f"Output: {output_dir}")
        print(f"Plots:  {plots_dir}")
        print(f"MinMax: {minmax_dir}")
        if skip_rename:
            print("\nNote: Skipping extraction and rename (reprocessing mode)")
        print()
    
    stage_num = 1
    
    # STAGE 1: Extract nested zips if requested
    if extract_zips:
        if verbose:
            print(f"\n[STAGE {stage_num}/{total_stages}] Extracting nested zip files...")
            print("-" * 70)
        
        # Create temp directory for extraction
        temp_extract_dir = download_dir / "_extracted"
        temp_extract_dir.mkdir(exist_ok=True)
        
        try:
            files_extracted, zips_processed = extract_flatten_zips(
                input_dir=download_dir,
                output_dir=temp_extract_dir,
                keep_zips=True,
                verbose=verbose
            )
            
            if files_extracted > 0:
                # Move extracted files back to download_dir
                for item in temp_extract_dir.iterdir():
                    if item.is_file():
                        dest = download_dir / item.name
                        if dest.exists():
                            # Generate unique name
                            counter = 1
                            while dest.exists():
                                dest = download_dir / f"{item.stem}_{counter}{item.suffix}"
                                counter += 1
                        item.rename(dest)
                
                if verbose:
                    print(f"✓ Extracted {files_extracted} files from {zips_processed} zip(s)")
        finally:
            # Cleanup temp directory
            if temp_extract_dir.exists():
                import shutil
                shutil.rmtree(temp_extract_dir, ignore_errors=True)
        
        stage_num += 1
    
    # STAGE 2: Rename media files (if not skipped)
    if not skip_rename:
        if verbose:
            print(f"\n[STAGE {stage_num}/{total_stages}] Renaming media files to timestamps...")
            print("-" * 70)
        
        rename_result = rename_media_folder(
            str(download_dir),
            log_dir=str(output_dir),
            delete_json_after=True,
            dry_run=False
        )
        
        if verbose:
            print(f"✓ Renamed {rename_result.get('renamed_media_zips', 0)} media file(s)")
            print(f"  Log files saved to: {output_dir}")
        
        stage_num += 1
    elif verbose:
        print(f"\n⏭ Skipping extraction and rename stages (reprocessing mode)")
    
    # STAGE 3: Process sessions
    if verbose:
        print(f"\n[STAGE {stage_num}/{total_stages}] Processing thermal sessions...")
        print("-" * 70)
    
    process_sessions_directory(
        sessions_dir=str(download_dir),
        valid_marker_ids=[0, 1, 2],
        output_dir=str(output_dir),
        frame_rate=frame_rate,
        display_rois=False,
        plot_contrast=plot_contrast,
        image_sequence=image_sequence,
        jobs=max(1, int(jobs)),
        write_excel=False,
        compute_stats=False,
        reuse_rois=reuse_rois,
        dark_thresh=dark_thresh,
        chessboard_size=chessboard,
        roi_scale=roi_scale,
        plots_dir=str(plots_dir),
        lenient_markers=lenient_markers,
    )
    
    if verbose:
        print("✓ Session processing complete")
    
    stage_num += 1
    
    # STAGE 4: Generate min/max summary
    if verbose:
        print(f"\n[STAGE {stage_num}/{total_stages}] Generating min/max analysis...")
        print("-" * 70)
    
    summary_path = summarize_minmax(
        csv_dir=output_dir,
        out_dir=minmax_dir,
        t_start=time_window[0],
        t_end=time_window[1],
        len_min=session_length[0],
        len_max=session_length[1],
        plots_dir=minmax_dir,
    )
    
    if verbose:
        if summary_path:
            print(f"✓ Analysis complete: {summary_path}")
    
    stage_num += 1
    
    # STAGE 5: Detect and organize outliers
    outlier_result = None
    if detect_outliers and summary_path:
        if verbose:
            print(f"\n[STAGE {stage_num}/{total_stages}] Detecting outliers (threshold: min ≤ {outlier_threshold})...")
            print("-" * 70)
        
        outlier_result = detect_and_organize_outliers(
            minmax_csv=summary_path,
            input_dir=download_dir,
            threshold=outlier_threshold,
            outlier_subfolder="_outliers",
            verbose=verbose
        )
    
    if verbose:
        print("\n" + "="*70)
        print("  PIPELINE COMPLETE")
        print("="*70)
        print(f"\nResults saved to:")
        print(f"  - Session CSVs: {output_dir}")
        print(f"  - Session plots: {plots_dir}")
        print(f"  - Min/Max analysis: {minmax_dir}")
        if outlier_result and outlier_result.get('outliers_found', 0) > 0:
            print(f"  - Outlier sessions: {outlier_result['outlier_dir']}")
        print()


def main():
    """Command-line interface for thermal pipeline"""
    ap = argparse.ArgumentParser(
        description='Integrated thermal data pipeline: Extract -> Rename -> Process -> Analyze',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    # Required paths
    ap.add_argument('--download-dir', required=True, type=Path,
                    help='Input folder with SmartHQ bulk media (zips)')
    ap.add_argument('--output', required=True, type=Path,
                    help='Output folder for per-session CSVs and logs')
    ap.add_argument('--plots-dir', required=True, type=Path,
                    help='Folder for per-session time-series plots')
    ap.add_argument('--minmax-dir', required=True, type=Path,
                    help='Folder for min/max analysis (CSV + Excel + plots)')
    
    # Extraction options
    ap.add_argument('--no-extract', action='store_true',
                    help='Skip zip extraction stage (files already extracted)')
    ap.add_argument('--skip-rename', action='store_true',
                    help='Skip rename stage (useful for reprocessing already-renamed data)')
    
    # Processing options
    ap.add_argument('--frame-rate', type=float, default=15.0,
                    help='Video frame rate')
    ap.add_argument('--image-sequence', action='store_true',
                    help='Process as image sequence instead of video')
    ap.add_argument('--plot-contrast', action='store_true', default=True,
                    help='Generate per-session contrast plots')
    ap.add_argument('--jobs', type=int, default=1,
                    help='Number of parallel processing workers')
    ap.add_argument('--reuse-rois', action='store_true', default=True,
                    help='Reuse previously saved ROIs if available')
    ap.add_argument('--dark-thresh', type=float, default=20.0,
                    help='Threshold for dark frame detection')
    
    # Analysis windows
    ap.add_argument('--window', nargs=2, type=float, default=[2.0, 7.0],
                    metavar=('T_START', 'T_END'),
                    help='Time window for min/max analysis (seconds)')
    ap.add_argument('--session-length', nargs=2, type=float, default=[4.0, 15.0],
                    metavar=('MIN_S', 'MAX_S'),
                    help='Valid session length range (seconds)')
    
    # Chessboard detection
    ap.add_argument('--chessboard', nargs=2, type=int, default=[7, 6],
                    metavar=('W', 'H'),
                    help='Chessboard pattern size (width height)')
    ap.add_argument('--roi-scale', type=float, default=0.40,
                    help='Scale factor for ROI size relative to squares')
    ap.add_argument('--lenient-markers', action='store_true', default=True,
                    help='Allow chessboard-only fallback if markers not detected')
    
    # Outlier detection
    ap.add_argument('--no-outlier-detection', action='store_true',
                    help='Skip outlier detection and organization')
    ap.add_argument('--outlier-threshold', type=float, default=0.39,
                    help='Min value threshold for outlier detection (default: 0.39)')
    
    # Other
    ap.add_argument('--quiet', action='store_true',
                    help='Minimal console output')
    
    args = ap.parse_args()
    
    run_pipeline(
        download_dir=args.download_dir,
        output_dir=args.output,
        plots_dir=args.plots_dir,
        minmax_dir=args.minmax_dir,
        extract_zips=not args.no_extract,
        skip_rename=args.skip_rename,
        frame_rate=args.frame_rate,
        image_sequence=args.image_sequence,
        plot_contrast=args.plot_contrast,
        jobs=args.jobs,
        reuse_rois=args.reuse_rois,
        dark_thresh=args.dark_thresh,
        time_window=tuple(args.window),
        session_length=tuple(args.session_length),
        chessboard=tuple(args.chessboard),
        roi_scale=args.roi_scale,
        lenient_markers=args.lenient_markers,
        detect_outliers=not args.no_outlier_detection,
        outlier_threshold=args.outlier_threshold,
        verbose=not args.quiet
    )


if __name__ == '__main__':
    main()
