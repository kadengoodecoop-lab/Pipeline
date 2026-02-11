import argparse
from datetime import datetime
from pathlib import Path
import re
import sys
import matplotlib.pyplot as plt
import pandas as pd
from typing import Optional

# Regex: 2025-10-23_22-23-11_results.csv
FILENAME_RE = re.compile(
    r'^\s*(\d{4})-(\d{2})-(\d{2})_(\d{2})-(\d{2})-(\d{2})_results\.csv$',
    re.IGNORECASE
)

def _extract_datetime(filename: str) -> Optional[datetime]:
    m = FILENAME_RE.match(filename)
    if not m:
        return None
    year, month, day, hour, minute, second = map(int, m.groups())
    return datetime(year, month, day, hour, minute, second)


def _collect_records(csv_dir: Path, session_length_min: float, session_length_max: float, time_start: float, time_end: float) -> list[dict]:
    records: list[dict] = []
    usecols = ['time_seconds', 'left', 'center', 'right']
    for file in sorted(csv_dir.glob('*_results.csv')):
        dt_val = _extract_datetime(file.name)
        if dt_val is None:
            continue
        df = pd.read_csv(file, usecols=usecols)
        df['time_seconds'] = pd.to_numeric(df['time_seconds'], errors='coerce')
        df = df.dropna(subset=['time_seconds'])
        if df.empty:
            continue
        session_length = df['time_seconds'].max() - df['time_seconds'].min()
        if not (session_length_min <= session_length <= session_length_max):
            print(f"Skipping {file.name}: session length = {session_length:.2f}s")
            continue
        windowed = df[(df['time_seconds'] >= time_start) & (df['time_seconds'] <= time_end)]
        if windowed.empty:
            continue
        # Skip sides that are entirely NaN in the window
        for side in ('left', 'center', 'right'):
            series = pd.to_numeric(windowed[side], errors='coerce')
            if series.dropna().empty:
                # nothing valid for this side in the window; skip
                continue
            records.append({'datetime': dt_val, 'side': side,
                            'min': float(series.min(skipna=True)),
                            'max': float(series.max(skipna=True))})
    return records


def _auto_ylim_start_at_zero(series_min: pd.Series, series_max: pd.Series) -> tuple[float, float]:
    """Return (0, ymax_with_padding). Always starts at 0 per user preference."""
    ymax = float(max(series_min.max(), series_max.max()))
    pad = max(0.05, 0.1 * ymax) if ymax > 0 else 0.05
    return (0.0, ymax + pad)


def _save_side_plots(df_summary: pd.DataFrame, base_name: str, plots_dir: Path) -> None:
    plots_dir.mkdir(parents=True, exist_ok=True)
    for side in ('left', 'center', 'right'):
        sub = df_summary[df_summary.side == side]
        if sub.empty:
            continue
        plt.figure()
        plt.scatter(sub['datetime'], sub['min_val'], marker='o', label=f'{side} min')
        plt.scatter(sub['datetime'], sub['max_val'], marker='x', label=f'{side} max')
        plt.title(f'{base_name} - {side.capitalize()} min/max over time')
        plt.xlabel('Datetime')
        plt.ylabel('Contrast')
        plt.ylim(_auto_ylim_start_at_zero(sub['min_val'], sub['max_val']))
        plt.grid()
        plt.legend()
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(plots_dir / f'{base_name}_{side}_min_max.png')
        plt.close()


def _save_overall_plot(df_summary: pd.DataFrame, base_name: str, plots_dir: Path) -> None:
    plots_dir.mkdir(parents=True, exist_ok=True)
    plt.figure()
    for side, color in zip(('left', 'center', 'right'), ('r', 'g', 'b')):
        sub = df_summary[df_summary.side == side]
        if sub.empty:
            continue
        plt.scatter(sub['datetime'], sub['min_val'], marker='o', c=color, label=f'{side} min')
        plt.scatter(sub['datetime'], sub['max_val'], marker='x', c=color, label=f'{side} max')
    plt.title(f'{base_name} - Modulation min/max over time')
    plt.xlabel('Datetime')
    plt.ylabel('Contrast')
    plt.ylim(_auto_ylim_start_at_zero(df_summary['min_val'], df_summary['max_val']))
    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.grid()
    plt.savefig(plots_dir / f'{base_name}_combined_min_max.png')
    plt.close()


def _write_excel(df_summary: pd.DataFrame, out_dir: Path, base_name: str) -> Path:
    xlsx_path = out_dir / f'{base_name}_min_max.xlsx'
    df_excel = df_summary[['datetime', 'side', 'min_val', 'max_val',
                           'time_window_start', 'time_window_end',
                           'session_length_min', 'session_length_max']].copy()
    df_excel['datetime'] = pd.to_datetime(df_excel['datetime']).dt.strftime('%Y-%m-%d %H:%M:%S')
    with pd.ExcelWriter(xlsx_path, engine='openpyxl') as writer:
        df_excel.to_excel(writer, index=False, sheet_name='min_max')
    return xlsx_path


def summarize_minmax(csv_dir: Path, out_dir: Path, *, t_start: float, t_end: float, len_min: float, len_max: float, plots_dir: Optional[Path] = None) -> Optional[Path]:
    records = _collect_records(csv_dir, len_min, len_max, t_start, t_end)
    if not records:
        print(f"No valid data found in {csv_dir!r}.")
        return None
    df_summary = pd.DataFrame.from_records(records)
    df_summary['datetime'] = pd.to_datetime(df_summary['datetime'])
    df_summary.sort_values('datetime', inplace=True)
    df_summary.rename(columns={'min': 'min_val', 'max': 'max_val'}, inplace=True)
    df_summary['time_window_start'] = t_start
    df_summary['time_window_end'] = t_end
    df_summary['session_length_min'] = len_min
    df_summary['session_length_max'] = len_max

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    plots_dir = Path(plots_dir) if plots_dir else out_dir
    plots_dir.mkdir(parents=True, exist_ok=True)

    base_name = Path(csv_dir).name
    csv_path = out_dir / f'{base_name}_min_max.csv'
    df_summary.to_csv(csv_path, index=False)

    _write_excel(df_summary, out_dir, base_name)
    _save_side_plots(df_summary, base_name, plots_dir)
    _save_overall_plot(df_summary, base_name, plots_dir)

    return csv_path

# Optional standalone CLI

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description='Summarize modulation CSV files and plot results.')
    p.add_argument('--csv-dir', type=Path, required=True)
    p.add_argument('-l', '--session-length-min', type=float, default=4.0)
    p.add_argument('-u', '--session-length-max', type=float, default=15.0)
    p.add_argument('-s', '--time-window-start', type=float, default=2.0)
    p.add_argument('-e', '--time-window-end', type=float, default=6.0)
    p.add_argument('--output-dir', type=Path, required=True)
    return p.parse_args()


def main() -> int:
    args = parse_args()
    csv_dir = args.csv_dir.expanduser()
    if not csv_dir.is_dir():
        print(f"CSV directory not found: {csv_dir}", file=sys.stderr)
        return 2
    if args.session_length_min > args.session_length_max:
        print('session-length-min must be <= session-length-max', file=sys.stderr)
        return 2
    if args.time_window_start >= args.time_window_end:
        print('time-window-start must be < time-window-end', file=sys.stderr)
        return 2

    summarize_minmax(csv_dir=csv_dir, out_dir=args.output_dir.expanduser(),
                     t_start=args.time_window_start, t_end=args.time_window_end,
                     len_min=args.session_length_min, len_max=args.session_length_max,
                     plots_dir=args.output_dir.expanduser())
    return 0

if __name__ == '__main__':
    sys.exit(main())
