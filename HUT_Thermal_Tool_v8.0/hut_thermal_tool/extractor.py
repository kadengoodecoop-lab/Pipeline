"""
Zip extraction utility with flattening and duplicate handling.
Streams files directly from zip archives without temporary extraction.
"""
import zipfile
import shutil
from pathlib import Path
from typing import Optional, Tuple


def safe_output_path(output_dir: Path, filename: str) -> Path:
    """
    Create a non-colliding output path in output_dir.
    If filename exists, append _1, _2, etc.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    candidate = output_dir / Path(filename).name

    if not candidate.exists():
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    i = 1
    while True:
        alt = output_dir / f"{stem}_{i}{suffix}"
        if not alt.exists():
            return alt
        i += 1


def extract_flatten_zips(
    input_dir: Path,
    output_dir: Path,
    keep_zips: bool = True,
    verbose: bool = True
) -> Tuple[int, int]:
    """
    Extract all zip files from input_dir, flattening contents into output_dir.
    
    Args:
        input_dir: Directory containing .zip files
        output_dir: Directory where extracted files will be placed (flattened)
        keep_zips: If True, keep original zip files; if False, delete after extraction
        verbose: Print progress messages
    
    Returns:
        Tuple of (number of files extracted, number of zips processed)
    """
    input_dir = input_dir.resolve()
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    if not input_dir.exists() or not input_dir.is_dir():
        raise FileNotFoundError(f"Input folder not found: {input_dir}")

    zip_files = sorted(input_dir.glob("*.zip"))
    if not zip_files:
        if verbose:
            print(f"No .zip files found in: {input_dir}")
        return 0, 0

    files_extracted = 0
    zips_processed = 0

    for zpath in zip_files:
        if verbose:
            print(f"Processing: {zpath.name}")

        try:
            with zipfile.ZipFile(zpath, "r") as zf:
                for info in zf.infolist():
                    # Skip directories
                    if info.is_dir():
                        continue

                    # Flatten: only base name
                    out_path = safe_output_path(output_dir, info.filename)

                    # Stream copy from zip to output (no temp extract)
                    with zf.open(info, "r") as src, open(out_path, "wb") as dst:
                        shutil.copyfileobj(src, dst, length=1024*1024)  # 1MB buffer

                    files_extracted += 1

            zips_processed += 1

            # Delete zip after successful extraction if requested
            if not keep_zips:
                zpath.unlink()

        except zipfile.BadZipFile:
            if verbose:
                print(f"WARNING: Not a valid zip file (skipped): {zpath}")
            continue
        except Exception as e:
            if verbose:
                print(f"ERROR processing {zpath}: {e}")
            continue

    if verbose:
        print(f"\nExtraction complete:")
        print(f"  - {files_extracted} file(s) extracted")
        print(f"  - {zips_processed} zip(s) processed")
        if not keep_zips:
            print(f"  - Original zips deleted")

    return files_extracted, zips_processed


def main():
    """Standalone CLI for extraction tool"""
    import argparse
    
    ap = argparse.ArgumentParser(
        description="Extract zip files with flattening and duplicate handling"
    )
    ap.add_argument("--input", required=True, help="Folder containing .zip files")
    ap.add_argument("--output", required=True, help="Folder where extracted files will be placed")
    ap.add_argument("--delete-zips", action="store_true", help="Delete original zips after extraction")
    ap.add_argument("--quiet", action="store_true", help="Minimal output")
    args = ap.parse_args()

    extract_flatten_zips(
        Path(args.input),
        Path(args.output),
        keep_zips=not args.delete_zips,
        verbose=not args.quiet
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
