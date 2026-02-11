# UPDATED contrast_proc.py (robust marker detection + fallbacks)
import re
from pathlib import Path
from tqdm import tqdm
import numpy as np
import cv2
import pandas as pd
import matplotlib.pyplot as plt
import tempfile
import shutil
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed


def list_sorted_directories(base_path=".", sort_order="asc"):
    base_path = Path(base_path)
    dirs = [p for p in base_path.iterdir() if p.is_dir()]
    reverse = sort_order.lower() == "desc"
    dirs.sort(key=lambda p: p.name.lower(), reverse=reverse)
    return dirs


def list_sorted_zip_files(base_path=".", sort_order="asc"):
    base_path = Path(base_path)
    zip_files = [p for p in base_path.iterdir() if p.is_file() and p.suffix.lower() == ".zip"]
    reverse = sort_order.lower() == "desc"
    zip_files.sort(key=lambda p: p.name.lower(), reverse=reverse)
    return zip_files


def extract_session_info(path: Path):
    if not path.is_dir():
        raise ValueError(f"Provided path is not a directory: {path}")
    jpeg_files = list(path.glob("*.jpeg"))
    count = len(jpeg_files)
    session_id = None
    pattern = re.compile(r"^(.+?)_OH_\d+\.jpeg$")
    for f in jpeg_files:
        m = pattern.match(f.name)
        if m:
            session_id = m.group(1)
            break
    if session_id is None:
        raise ValueError(f"No valid .jpeg files found in directory: {path}")
    return session_id, count


def _preprocess_variants(gray):
    """Generate simple pre-processing variants to improve ArUco detection."""
    variants = [gray]
    try:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        variants.append(clahe.apply(gray))
    except Exception:
        pass
    variants.append(cv2.GaussianBlur(gray, (3, 3), 0))
    return variants


def _try_aruco_detect(frame_gray, dict_id, parameters):
    dictionary = cv2.aruco.getPredefinedDictionary(dict_id)
    detector = cv2.aruco.ArucoDetector(dictionary, parameters)
    return detector.detectMarkers(frame_gray)


def search_for_markers(cap, marker_ids=None, *, max_probes=200, dict_candidates=None):
    """Optimized marker search with early exit"""
    if marker_ids is None:
        return False, {}
    # dictionaries to try (most likely first)
    dict_candidates = dict_candidates or [
        cv2.aruco.DICT_4X4_250,
        cv2.aruco.DICT_4X4_100,
        cv2.aruco.DICT_5X5_250,
        cv2.aruco.DICT_5X5_100,
    ]
    parameters = cv2.aruco.DetectorParameters()
    found = [False] * len(marker_ids)
    marker_centers = {}
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    # Reduced probes for speed
    stride = max(1, frame_count // max(1, min(max_probes, frame_count)))
    for fn in range(0, frame_count, stride):
        cap.set(cv2.CAP_PROP_POS_FRAMES, fn)
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        for g in _preprocess_variants(gray):
            detected = False
            for dct in dict_candidates:
                markerCorners, markerIds, _ = _try_aruco_detect(g, dct, parameters)
                if markerIds is not None and len(markerIds) > 0:
                    detected = True
                    for corners, mid in zip(markerCorners, markerIds):
                        mid = int(mid[0])
                        corners = corners[0]
                        if mid in marker_ids:
                            center = np.round(np.mean(corners, 0)).astype(int)
                            marker_centers[mid] = center
                            found[marker_ids.index(mid)] = True
                    break  # break dict loop if anything detected
            if all(found):
                return True, marker_centers
            if detected:
                # if some non-target IDs detected, keep scanning
                pass
    return all(found), marker_centers


def get_rois(image, chessboard_size):
    rois_list = []
    chess_found, chess_corners = cv2.findChessboardCorners(image, chessboard_size, None)
    if chess_found:
        corners_refined = cv2.cornerSubPix(
            image, chess_corners, (11, 11), (-1, -1),
            (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
        )
        rois_black, rois_white = [], []
        for i in range(chessboard_size[1] - 1):
            for j in range(chessboard_size[0] - 1):
                cx = (
                    corners_refined[i * chessboard_size[0] + j][0][0]
                    + corners_refined[i * chessboard_size[0] + j + 1][0][0]
                    + corners_refined[(i + 1) * chessboard_size[0] + j][0][0]
                    + corners_refined[(i + 1) * chessboard_size[0] + j + 1][0][0]
                ) / 4
                cy = (
                    corners_refined[i * chessboard_size[0] + j][0][1]
                    + corners_refined[i * chessboard_size[0] + j + 1][0][1]
                    + corners_refined[(i + 1) * chessboard_size[0] + j][0][1]
                    + corners_refined[(i + 1) * chessboard_size[0] + j + 1][0][1]
                ) / 4
                square_width = abs(corners_refined[i * chessboard_size[0] + j + 1][0][0] -
                                   corners_refined[i * chessboard_size[0] + j][0][0])
                square_height = abs(corners_refined[(i + 1) * chessboard_size[0] + j][0][1] -
                                    corners_refined[i * chessboard_size[0] + j][0][1])
                scale = float(globals().get('ROI_SCALE', 0.40))
                roi_w = square_width * scale
                roi_h = square_height * scale
                roi = (int(cx - roi_w / 2), int(cy - roi_h / 2), int(roi_w), int(roi_h))
                if (i + j) % 2 == 0:
                    rois_black.append(roi)
                else:
                    rois_white.append(roi)
        rois_list = [rois_black, rois_white]
    return rois_list


def chessboard_roi(cap, marker_centers=None):
    if marker_centers is None:
        return {}
    chessboard_size = globals().get('CHESSBOARD_SIZE', (7, 6))
    target_props = {}
    num_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    for mid, center in marker_centers.items():
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        for _ in range(num_frames):
            ret, frame = cap.read()
            if not ret:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            mask = np.zeros_like(gray)
            cx, cy = (center[0], center[1])
            roi_w = int(globals().get('MARKER_MASK_W', 250))
            roi_h = int(globals().get('MARKER_MASK_H', 400))
            pt0 = (cx - roi_w, cy - roi_h)
            pt1 = (cx + roi_w, cy)
            cv2.rectangle(mask, pt0, pt1, 255, -1)
            masked = cv2.bitwise_and(gray, gray, mask=mask)
            roi_list = get_rois(masked, chessboard_size)
            if len(roi_list) > 0:
                target_props[mid] = {"black": roi_list[0], "white": roi_list[1]}
                break
    return target_props


def _detect_chessboards_by_thirds(cap, chessboard_size):
    """
    Marker-less fallback:
    - Split first valid frame into three vertical bands (left/center/right).
    - Find chessboard in each band; if found, build ROI sets via get_rois().
    Returns a dict keyed 0/1/2 mirroring expected marker IDs.
    """
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    ret, frame = cap.read()
    if not ret:
        return {}
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    H, W = gray.shape[:2]
    thirds = [(0, W // 3), (W // 3, 2 * W // 3), (2 * W // 3, W)]
    props = {}
    for idx, (x0, x1) in enumerate(thirds):
        band = gray[:, x0:x1]
        rois_list = get_rois(band, chessboard_size)
        if len(rois_list) > 0:
            # offset band ROIs back to full-frame coordinates
            rois_b = [(x0 + x, y, w, h) for (x, y, w, h) in rois_list[0]]
            rois_w = [(x0 + x, y, w, h) for (x, y, w, h) in rois_list[1]]
            props[idx] = {"black": rois_b, "white": rois_w}
    return props


def draw_rois(frame, target_props):
    for mid in target_props.keys():
        for roi in target_props[mid]["white"]:
            cv2.rectangle(frame, (roi[0], roi[1]), (roi[0] + roi[2], roi[1] + roi[3]), (255, 0, 0), 2)
        for roi in target_props[mid]["black"]:
            cv2.rectangle(frame, (roi[0], roi[1]), (roi[0] + roi[2], roi[1] + roi[3]), (0, 0, 255), 2)


def calculate_contrast(frame, roi_black, roi_white):
    H, W = frame.shape[:2]

    def crop(roi):
        x, y, w, h = roi
        x2, y2 = x + w, y + h
        x, y = max(0, x), max(0, y)
        x2, y2 = min(W, x2), min(H, y2)
        if x2 <= x or y2 <= y:
            return None
        return frame[y:y2, x:x2]

    rb = crop(roi_black)
    rw = crop(roi_white)
    if rb is None or rw is None or rb.size == 0 or rw.size == 0:
        return 0.0
    mean_black = float(np.mean(rb))
    mean_white = float(np.mean(rw))
    denom = (mean_white + mean_black)
    if denom == 0:
        return 0.0
    contrast = (mean_white - mean_black) / denom
    return float(np.clip(contrast, -1.0, 1.0))


def plot_contrast_values(df, output_filename):
    title = Path(output_filename).stem
    ax = df.plot(x='time_seconds', y=['left', 'center', 'right'], figsize=(15, 8),
                 title=title, grid=True, marker='.')
    ax.set_xlabel('Time [s]')
    ax.set_ylabel('Contrast')
    plt.savefig(output_filename)
    plt.close()


def process_session_video(
    session_dir,
    valid_marker_ids,
    output_dir='.',
    frame_rate=15,
    display_rois=False,
    plot_contrast=False,
    lenient_markers=False,
    compute_stats=False,
    write_excel=False,
    reuse_rois=False,
    dark_thresh=20.0,
    chessboard_size=(7, 6),
    roi_scale=0.40,
    plots_dir=None,
):
    import json
    session_dir = Path(session_dir)
    is_zip = session_dir.is_file() and session_dir.suffix.lower() == ".zip"
    temp_dir = None
    target_props = None

    try:
        if is_zip:
            temp_dir = tempfile.mkdtemp(prefix="session_")
            with zipfile.ZipFile(session_dir, "r") as zf:
                zf.extractall(temp_dir)
            working_dir = Path(temp_dir)
            if not any(working_dir.glob("*.jpeg")):
                for child in working_dir.iterdir():
                    if child.is_dir() and any(child.glob("*.jpeg")):
                        working_dir = child
                        break
        else:
            working_dir = session_dir

        session_id, _ = extract_session_info(working_dir)
        image_pattern = f"{session_id}_OH_%d.jpeg"
        cap = cv2.VideoCapture(str(working_dir / image_pattern))
        if not cap.isOpened():
            print("Error: Could not open image sequence.")
            return
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        out_name_base = session_dir.stem if is_zip else session_dir.name
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        rois_json = output_dir / f"{out_name_base}_rois.json"
        if reuse_rois and rois_json.exists():
            with open(rois_json, "r") as f:
                target_props = json.load(f)
        else:
            all_found, marker_centers = search_for_markers(
                cap, valid_marker_ids,
                max_probes=400,
                dict_candidates=None,
            )
            if not all_found:
                print("Warning: Could not find all ArUco markers. Trying chessboard-only fallback…")
                # Fallback to marker-less detection
                globals()['CHESSBOARD_SIZE'] = chessboard_size
                globals()['ROI_SCALE'] = roi_scale
                target_props = _detect_chessboards_by_thirds(cap, chessboard_size)
                if len(target_props) == 0:
                    print("Error: Fallback chessboard detection also failed.")
                    print(f"Found {len(marker_centers)} markers with IDs: {list(marker_centers.keys())}")
                    # save a debug frame
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok, frm = cap.read()
                    if ok:
                        dbg = output_dir / f"{out_name_base}_firstframe_debug.png"
                        cv2.imwrite(str(dbg), frm)
                    cap.release()
                    return
            # when markers found, compute chessboard ROIs around them
            globals()['CHESSBOARD_SIZE'] = chessboard_size
            globals()['ROI_SCALE'] = roi_scale
            if target_props is None:  # means markers were found
                target_props = chessboard_roi(cap, marker_centers)
            if len(target_props) != len(valid_marker_ids):
                if lenient_markers:
                    print("Warning: Proceeding with partial chessboard ROI set.")
                else:
                    print("Error: Could not find all chessboards.")
                    print(f"Found {len(target_props)} chessboards with IDs: {list(target_props.keys())}")
                    cap.release()
                    return

        if display_rois:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            for _ in range(frame_count):
                ret, frame = cap.read()
                if not ret:
                    break
                draw_rois(frame, target_props)
                cv2.putText(frame, str(session_dir.name), (30, 50), cv2.FONT_HERSHEY_PLAIN,
                            fontScale=2.0, color=(255, 0, 0), thickness=2)
                cv2.imshow("Chessboard ROIs", frame)
                cv2.waitKey(1)
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

        # Normalize columns to left/center/right by x-order if we’re in fallback/partial mode
        if set(target_props.keys()) - set(valid_marker_ids):
            def roi_x_center(rois):
                return float(np.mean([x + w / 2 for (x, y, w, h) in rois])) if rois else np.nan
            order = sorted([(k, roi_x_center(target_props[k]["white"])) for k in target_props.keys()], key=lambda t: t[1])
            remap = {order[i][0]: i for i in range(len(order))}  # 0,1,2 left→right
        else:
            remap = {mid: mid for mid in target_props.keys()}

        results = {mid: [] for mid in target_props}
        for _ in range(frame_count):
            ret, frame = cap.read()
            if not ret:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            for mid in target_props:
                if float(np.mean(gray)) < float(dark_thresh):
                    results[mid].append(np.nan)
                    continue
                vals = []
                blacks = target_props[mid]["black"]
                whites = target_props[mid]["white"]
                for k in range(len(blacks)):
                    vals.append(calculate_contrast(gray, blacks[k], whites[k]))
                results[mid].append(float(np.round(np.mean(vals), 3)))

        cap.release()
        # Build dataframe and guarantee left/center/right columns exist
        df_contrast = pd.DataFrame({remap.get(k, k): v for k, v in results.items()}).sort_index(axis=1).rename(columns={0: "left", 1: "center", 2: "right"})
        for col in ["left", "center", "right"]:
            if col not in df_contrast.columns:
                df_contrast[col] = np.nan
        df_contrast = df_contrast[["left", "center", "right"]]
        df_contrast = df_contrast.ffill(limit=3)

        df = pd.DataFrame({"frame_number": range(len(df_contrast))})
        df["time_seconds"] = (df["frame_number"] / float(frame_rate)).round(3)
        df = pd.concat([df, df_contrast], axis=1)

        path_results = output_dir / f"{out_name_base}_results.csv"
        df.to_csv(path_results, index=False)

        if not rois_json.exists():
            with open(rois_json, "w") as f:
                json.dump(target_props, f)

        cap2 = cv2.VideoCapture(str(working_dir / image_pattern))
        ret, preview = cap2.read()
        if ret:
            draw_rois(preview, target_props)
            cv2.imwrite(str(output_dir / f"{out_name_base}_rois_overlay.png"), preview)
        cap2.release()

        positions = ["left", "center", "right"]
        if compute_stats:
            stats = df[positions].agg(["min", "max", "mean", "median", "std"]).T.reset_index().rename(columns={"index": "position"})
            idx_min = {p: df[p].idxmin() for p in positions}
            idx_max = {p: df[p].idxmax() for p in positions}
            when = []
            for p in positions:
                i_min, i_max = int(idx_min[p]), int(idx_max[p])
                when.append({
                    "position": p,
                    "min_value": float(df.loc[i_min, p]),
                    "min_time_s": float(df.loc[i_min, "time_seconds"]),
                    "min_frame": int(df.loc[i_min, "frame_number"]),
                    "max_value": float(df.loc[i_max, p]),
                    "max_time_s": float(df.loc[i_max, "time_seconds"]),
                    "max_frame": int(df.loc[i_max, "frame_number"]),
                })
            when_df = pd.DataFrame(when)
            when_df.merge(stats, on="position").to_csv(output_dir / f"{out_name_base}_stats.csv", index=False)

        if write_excel:
            from openpyxl.chart import LineChart, Reference
            with pd.ExcelWriter(output_dir / f"{out_name_base}_summary.xlsx", engine="openpyxl") as writer:
                df.to_excel(writer, index=False, sheet_name="data")
                if compute_stats:
                    stats.to_excel(writer, index=False, sheet_name="stats")
                    when_df.to_excel(writer, index=False, sheet_name="extrema")
                ws = writer.book["data"]
                chart = LineChart(); chart.title = f"{out_name_base} – Contrast vs Time"
                chart.x_axis.title = "Time [s]"; chart.y_axis.title = "Contrast"
                max_row = ws.max_row
                xref = Reference(ws, min_col=2, min_row=2, max_col=2, max_row=max_row)
                for col in range(3, 6):
                    sref = Reference(ws, min_col=col, min_row=1, max_row=max_row)
                    chart.add_data(sref, titles_from_data=True)
                chart.set_categories(xref)
                ws.add_chart(chart, "H2")

        if plot_contrast:
            if plots_dir:
                plots_dir = Path(plots_dir)
                plots_dir.mkdir(parents=True, exist_ok=True)
                path_plot = plots_dir / f"{out_name_base}_plot.png"
            else:
                path_plot = output_dir / f"{out_name_base}_plot.png"
            plot_contrast_values(df, path_plot)

    finally:
        if temp_dir is not None and Path(temp_dir).exists():
            shutil.rmtree(temp_dir, ignore_errors=True)


def process_sessions_directory(
    sessions_dir,
    valid_marker_ids,
    output_dir='.',
    frame_rate=15,
    display_rois=False,
    plot_contrast=False,
    image_sequence=False,
    jobs=1,
    write_excel=False,
    compute_stats=False,
    reuse_rois=False,
    dark_thresh=20.0,
    chessboard_size=(7, 6),
    roi_scale=0.40,
    plots_dir=None,
    lenient_markers=False,
):
    sessions_list = list_sorted_directories(sessions_dir) if image_sequence else list_sorted_zip_files(sessions_dir)
    if jobs == 1:
        for session_dir in tqdm(sessions_list, desc="Processing sessions", position=0):
            process_session_video(
                session_dir=session_dir,
                valid_marker_ids=valid_marker_ids,
                output_dir=output_dir,
                frame_rate=frame_rate,
                display_rois=display_rois,
                plot_contrast=plot_contrast,
                lenient_markers=lenient_markers,
                compute_stats=compute_stats,
                write_excel=write_excel,
                reuse_rois=reuse_rois,
                dark_thresh=dark_thresh,
                chessboard_size=chessboard_size,
                roi_scale=roi_scale,
                plots_dir=plots_dir,
            )
    else:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            futs = [
                ex.submit(
                    process_session_video,
                    s, valid_marker_ids, output_dir, frame_rate, False, plot_contrast,
                    lenient_markers, compute_stats, write_excel, reuse_rois, dark_thresh, chessboard_size,
                    roi_scale, plots_dir,
                )
                for s in sessions_list
            ]
            for _ in tqdm(as_completed(futs), total=len(futs), desc=f"Processing ({jobs} workers)"):
                pass
