import os
import re
import csv
import json
import zipfile
import datetime as dt
from typing import Optional, Dict, List, Tuple, Iterable

MEDIA_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".heic"}
JSON_TIME_KEYS = ["CVML_SessionTimeReadable", "CVML_SessionTime"]
ILLEGAL_CHARS = r'<>:"/\\\n?*'

USE_TIME_FALLBACK = True
TIME_FALLBACK_MAX_SECONDS = 300
TIME_SUPPORT_WINDOW_SECONDS = 600

GUID_RE = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")

RE_ISO = re.compile(r"(?P<Y>20\d{2})[-_/\.](?P<M>\d{2})[-_/\.](?P<D>\d{2})(?:[T _-])(?P<h>\d{2})(?:[:\-])(?P<m>\d{2})(?:[:\-])(?P<s>\d{2})")
RE_COMPACT = re.compile(r"(?P<Y>20\d{2})(?P<M>\d{2})(?P<D>\d{2})[T _\-]?(?P<h>\d{2})(?P<m>\d{2})(?P<s>\d{2})")
RE_EPOCH = re.compile(r"(?<!\d)(?P<epoch>\d{10}|\d{13})(?!\d)")


def sanitize_filename(name: str, repl: str = "_") -> str:
    name = re.sub(f"[{re.escape(ILLEGAL_CHARS)}]", repl, name)
    name = re.sub(r"\s+", "_", name).strip("_")
    return name


def unique_path(path: str) -> str:
    base, ext = os.path.splitext(path)
    i = 1
    cand = path
    while os.path.exists(cand):
        cand = f"{base} ({i}){ext}"
        i += 1
    return cand


def is_probably_zip(path: str) -> bool:
    if not os.path.isfile(path):
        return False
    try:
        with open(path, "rb") as f:
            return f.read(4) == b"PK\x03\x04"
    except Exception:
        return False


def ensure_zip_extensions(folder: str, *, dry_run: bool = False) -> int:
    renamed = 0
    for fn in os.listdir(folder):
        fp = os.path.join(folder, fn)
        if not os.path.isfile(fp):
            continue
        lo = fn.lower()
        if lo.endswith((".jpg", ".jpeg")) and is_probably_zip(fp):
            newp = unique_path(os.path.join(folder, os.path.splitext(fn)[0] + ".zip"))
            if not dry_run:
                os.rename(fp, newp)
            renamed += 1
    return renamed


def list_zip_members(zp: str) -> List[str]:
    with zipfile.ZipFile(zp, "r") as z:
        return z.namelist()


def is_json_only_zip(zp: str) -> bool:
    try:
        names = list_zip_members(zp)
    except Exception:
        return False
    has_json = any(n.lower().endswith(".json") for n in names)
    has_media = any(os.path.splitext(n)[1].lower() in MEDIA_EXTS and not n.endswith("/") for n in names)
    return has_json and not has_media


def is_media_only_zip(zp: str) -> bool:
    try:
        names = list_zip_members(zp)
    except Exception:
        return False
    has_json = any(n.lower().endswith(".json") for n in names)
    has_media = any(os.path.splitext(n)[1].lower() in MEDIA_EXTS and not n.endswith("/") for n in names)
    return has_media and not has_json


def normalize_base_noext(name: str) -> str:
    base = os.path.basename(str(name))
    for ext in (".zip", ".jpg", ".jpeg"):
        if base.lower().endswith(ext):
            base = base[:-len(ext)]
            break
    return re.sub(r"[\s_]+", "", base.lower())


def deep_iter_strings(obj) -> Iterable[str]:
    if isinstance(obj, dict):
        for v in obj.values():
            yield from deep_iter_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from deep_iter_strings(v)
    elif isinstance(obj, str):
        yield obj


def read_first_json(zippath: str):
    try:
        with zipfile.ZipFile(zippath, "r") as z:
            json_files = [n for n in z.namelist() if n.lower().endswith(".json")]
            for jf in json_files:
                try:
                    raw = z.read(jf)
                    try:
                        return json.loads(raw.decode("utf-8"))
                    except UnicodeDecodeError:
                        return json.loads(raw.decode("latin-1"))
                except Exception:
                    continue
    except Exception:
        return None
    return None


def parse_timestamp_string(s: str) -> Optional[dt.datetime]:
    if not s:
        return None
    s = str(s).strip()
    s = re.sub(r"\s*\[.*?\]\s*", " ", s)
    s = s.replace("T", " ").replace("Z", "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def parse_json_timestamp(data) -> Tuple[Optional[str], Optional[dt.datetime]]:
    ts_raw = None
    if isinstance(data, dict):
        for k in JSON_TIME_KEYS:
            v = data.get(k)
            if v:
                ts_raw = str(v)
                break
        if not ts_raw:
            for s in deep_iter_strings(data):
                tdt = parse_timestamp_string(s)
                if tdt:
                    ts_raw = s
                    break
    if not ts_raw:
        return None, None
    t_dt = parse_timestamp_string(ts_raw)
    if not t_dt:
        return None, None
    ts_name = sanitize_filename(t_dt.strftime("%Y-%m-%d_%H-%M-%S"))
    return ts_name, t_dt


def scan_media_zip_for_guids_and_time(zippath: str) -> Tuple[set, Optional[dt.datetime]]:
    guids = set()
    earliest = None
    try:
        with zipfile.ZipFile(zippath, "r") as z:
            for info in z.infolist():
                m = GUID_RE.search(info.filename)
                if m:
                    guids.add(m.group(0).lower())
                ext = os.path.splitext(info.filename)[1].lower()
                if ext in MEDIA_EXTS and not info.filename.endswith('/'):
                    y, mth, d, hh, mm, ss = info.date_time
                    t = dt.datetime(y, mth, d, hh, mm, ss)
                    if earliest is None or t < earliest:
                        earliest = t
    except Exception:
        return guids, None
    return guids, earliest


def estimate_media_time_from_zip(zippath: str) -> Optional[dt.datetime]:
    _, earliest = scan_media_zip_for_guids_and_time(zippath)
    if earliest:
        return earliest
    try:
        return dt.datetime.fromtimestamp(os.path.getmtime(zippath))
    except Exception:
        return None


def _safe_dt(Y, M, D, h, m, s) -> Optional[dt.datetime]:
    try:
        Y = int(Y); M = int(M); D = int(D); h = int(h); m = int(m); s = int(s)
        if not (2000 <= Y <= 2099):
            return None
        if not (1 <= M <= 12 and 1 <= D <= 31):
            return None
        if not (0 <= h <= 23 and 0 <= m <= 59 and 0 <= s <= 59):
            return None
        return dt.datetime(Y, M, D, h, m, s)
    except Exception:
        return None


def timestamp_from_filename(fn: str) -> Optional[dt.datetime]:
    base = os.path.basename(fn)
    m = RE_ISO.search(base)
    if m:
        gd = m.groupdict(); t = _safe_dt(gd['Y'], gd['M'], gd['D'], gd['h'], gd['m'], gd['s'])
        if t: return t
    m = RE_COMPACT.search(base)
    if m:
        gd = m.groupdict(); t = _safe_dt(gd['Y'], gd['M'], gd['D'], gd['h'], gd['m'], gd['s'])
        if t: return t
    m = RE_EPOCH.search(base)
    if m:
        v = m.group('epoch')
        try:
            n = int(v); sec = (n/1000.0) if len(v)==13 else float(n)
            if not (946684800 <= sec <= 4102444800):
                return None
            return dt.datetime.fromtimestamp(sec)
        except Exception:
            return None
    return None


def score_candidate(link_type: str, delta_seconds: Optional[float]) -> int:
    base = 1000 if link_type=='guid' else 700 if link_type=='name-fuzzy' else 400
    if delta_seconds is not None and delta_seconds <= TIME_SUPPORT_WINDOW_SECONDS:
        base += int(max(0, 300 - delta_seconds))
    return base


def delete_json_only_zips(folder: str, json_zips: List[str], *, dry_run: bool=False):
    for name in json_zips:
        p = os.path.join(folder, name)
        if dry_run: continue
        try: os.remove(p)
        except Exception: pass


def rename_media_folder(folder: str, *, log_dir: Optional[str]=None, delete_json_after: bool=True, dry_run: bool=False) -> Dict[str, object]:
    if not folder or not os.path.isdir(folder):
        raise FileNotFoundError(f"Folder not found: {folder}")

    log_dir = log_dir or folder
    os.makedirs(log_dir, exist_ok=True)

    ensure_zip_extensions(folder, dry_run=dry_run)

    all_zips = [fn for fn in os.listdir(folder) if os.path.isfile(os.path.join(folder, fn)) and fn.lower().endswith('.zip')]
    json_zips: List[str] = []
    media_zips: List[str] = []
    media_by_guid: Dict[str, str] = {}
    media_by_fuzzy: Dict[str, str] = {}
    media_time: Dict[str, Optional[dt.datetime]] = {}
    json_info: Dict[str, Dict[str, object]] = {}

    for fn in sorted(all_zips):
        fp = os.path.join(folder, fn)
        if not zipfile.is_zipfile(fp):
            continue
        if is_json_only_zip(fp):
            json_zips.append(fn)
            data = read_first_json(fp)
            ts_name, ts_dt = (None, None)
            if isinstance(data, dict):
                ts_name, ts_dt = parse_json_timestamp(data)
            json_info[fn] = {'data': data, 'ts_name': ts_name, 'ts_dt': ts_dt}
        elif is_media_only_zip(fp):
            media_zips.append(fn)
            guids = set()
            outer = GUID_RE.search(fn)
            if outer: guids.add(outer.group(0).lower())
            inner_guids, inner_earliest = scan_media_zip_for_guids_and_time(fp)
            guids.update(inner_guids)
            for g in guids:
                media_by_guid[g] = fn
            media_by_fuzzy[normalize_base_noext(fn)] = fn
            media_time[fn] = inner_earliest if inner_earliest else estimate_media_time_from_zip(fp)

    candidates: List[Tuple[int,float,str,str,str,str,str]] = []
    for jzip in json_zips:
        info = json_info.get(jzip, {})
        data = info.get('data'); ts_name = (info.get('ts_name') or ''); ts_dt = info.get('ts_dt')
        if not isinstance(data, dict) or not ts_name:
            continue
        found_guids=set(); found_fuzzies=set()
        for s in deep_iter_strings(data):
            if not s: continue
            gm = GUID_RE.search(s)
            if gm: found_guids.add(gm.group(0).lower())
            fz = normalize_base_noext(s)
            if fz: found_fuzzies.add(fz)
        for g in found_guids:
            if g in media_by_guid:
                mzip = media_by_guid[g]
                delta = 1e12
                if ts_dt and media_time.get(mzip):
                    delta = abs((media_time[mzip]-ts_dt).total_seconds())
                candidates.append((score_candidate('guid', None if delta>1e11 else float(delta)), float(delta), jzip, 'guid', g, mzip, ts_name))
        for fz in found_fuzzies:
            if fz in media_by_fuzzy:
                mzip = media_by_fuzzy[fz]
                delta = 1e12
                if ts_dt and media_time.get(mzip):
                    delta = abs((media_time[mzip]-ts_dt).total_seconds())
                candidates.append((score_candidate('name-fuzzy', None if delta>1e11 else float(delta)), float(delta), jzip, 'name-fuzzy', fz, mzip, ts_name))
        if USE_TIME_FALLBACK and ts_dt:
            for mzip in media_zips:
                t = media_time.get(mzip)
                if t is None: continue
                delta = abs((t-ts_dt).total_seconds())
                if delta <= TIME_FALLBACK_MAX_SECONDS:
                    candidates.append((score_candidate('time-nearest', float(delta)), float(delta), jzip, 'time-nearest', str(ts_dt), mzip, ts_name))

    candidates.sort(key=lambda x: (-x[0], x[1]))
    assigned_json=set(); assigned_media=set()
    pairs: List[Tuple[str,str]] = []
    audit_rows: List[Tuple[str,str,str,str,str]] = []
    undo_rows: List[Tuple[str,str]] = []

    for score, delta, jzip, link_type, link_value, mzip, ts_name in candidates:
        if jzip in assigned_json or mzip in assigned_media:
            continue
        assigned_json.add(jzip); assigned_media.add(mzip)
        pairs.append((mzip, ts_name))
        audit_rows.append((jzip, link_type, link_value, mzip, ts_name))

    for jzip in json_zips:
        if jzip not in assigned_json:
            ts_name = (json_info.get(jzip, {}).get('ts_name') or '')
            audit_rows.append((jzip, 'unmatched', '', '', ts_name))

    renamed=0
    for media_fn, ts_name in pairs:
        src = os.path.join(folder, media_fn)
        dst = unique_path(os.path.join(folder, sanitize_filename(ts_name)+'.zip'))
        if dry_run: continue
        try:
            os.rename(src, dst)
            undo_rows.append((os.path.basename(dst), media_fn))
            renamed += 1
        except Exception:
            pass

    unmatched_media = [m for m in media_zips if m not in assigned_media]
    for media_fn in unmatched_media:
        src = os.path.join(folder, media_fn)
        t = timestamp_from_filename(media_fn) or media_time.get(media_fn)
        if t is None:
            try: t = dt.datetime.fromtimestamp(os.path.getmtime(src))
            except Exception: t=None
        if t is None: continue
        ts_name = sanitize_filename(t.strftime('%Y-%m-%d_%H-%M-%S'))
        dst = unique_path(os.path.join(folder, ts_name + '.zip'))
        if dry_run: continue
        try:
            os.rename(src, dst)
            undo_rows.append((os.path.basename(dst), media_fn))
            renamed += 1
            audit_rows.append(('', 'media-fallback', '', media_fn, ts_name))
        except Exception:
            pass

    try:
        with open(os.path.join(log_dir, '_pairing_audit.csv'), 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['json_zip','link_type','link_value','media_zip','timestamp_name'])
            w.writerows(audit_rows)
    except Exception:
        pass

    try:
        with open(os.path.join(log_dir, '_rename_undo.csv'), 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['current_name','original_name'])
            w.writerows(undo_rows)
    except Exception:
        pass

    if delete_json_after:
        delete_json_only_zips(folder, json_zips, dry_run=dry_run)

    return {'renamed_media_zips': renamed, 'json_zips': len(json_zips), 'media_zips': len(media_zips), 'log_dir': log_dir, 'dry_run': dry_run}
