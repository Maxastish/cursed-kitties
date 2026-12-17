"""
Cat Mod for Phasmophobia: texture replacement tool.

Commands:
    python catmod.py                 interactive menu
    python catmod.py apply           install the mod according to mapping.json
    python catmod.py restore         restore original game files from backup
    python catmod.py scan            list candidate textures and export previews
    python catmod.py preview         build preview images of the modded textures

The tool modifies only local game files. Originals are copied to the "backup"
folder before the first modification and can be restored at any time.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import stat
import sys
import time
import traceback
import zipfile
from io import BytesIO
from pathlib import Path

try:
    import numpy as np
    import UnityPy
    from PIL import Image, ImageFilter
    from UnityPy.enums import TextureFormat
except ImportError:  # pragma: no cover
    print("Не найдены библиотеки мода. Запустите установку через install.bat.")
    sys.exit(1)

ROOT = Path(__file__).resolve().parent
BACKUP_DIR = ROOT / "backup"
SCAN_DIR = ROOT / "scan"
PREVIEW_DIR = ROOT / "preview"
MAPPING_FILE = ROOT / "mapping.json"
SETTINGS_FILE = ROOT / "settings.json"
TEXTURES = ROOT / "textures"
TEXTURE_PACK = ROOT / "textures.zip"
GAME_FOLDER_NAME = "Phasmophobia"
DATA_FOLDER_NAME = "Phasmophobia_Data"
DEFAULT_KEYWORDS = ["tarot", "card", "ouija", "planchette", "summon", "pentagram", "circle",
                    "music", "mirror", "voodoo", "doll", "monkey", "paw", "cursed"]
ENCODABLE = {TextureFormat.RGBA32, TextureFormat.ARGB32, TextureFormat.RGB24, TextureFormat.DXT1,
             TextureFormat.DXT5, TextureFormat.BC7, TextureFormat.DXT1Crunched, TextureFormat.DXT5Crunched}
STYLES = {"A": "Крафт и силуэты", "B": "Пастельный витраж", "C": "Манга и растр", "D": "Тёмный модерн"}
STYLE_MENU = {str(i): label for i, label in enumerate(STYLES.values(), 1)}
STYLE_BY_NUMBER = {str(i): code for i, code in enumerate(STYLES, 1)}
NUMBER_BY_STYLE = {code: num for num, code in STYLE_BY_NUMBER.items()}
ITEMS = {"tarot": "Карты Таро", "ouija": "Доска Уиджи и планшетка", "summon": "Круг призыва", "mirror": "Зеркало",
         "voodoo": "Кукла вуду", "paw": "Обезьянья лапа", "music": "Музыкальная шкатулка"}
EDITIONS = {
    "1": ("Стандарт", "regular", "classic"),
    "2": ("В уникальных костюмах", "regular", "costume"),
    "3": ("Новогодние костюмы", "newyear", "classic"),
}
EDITION_LABELS = {
    "classic": "Стандарт",
    "costume": "В уникальных костюмах",
    "newyear": "Новогодние костюмы",
}


# ---------------------------------------------------------------- utilities
LOG_FILE = Path(__file__).resolve().parent / "catmod.log"


def log(msg: str) -> None:
    print(msg, flush=True)
    try:
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(msg + "\n")
    except OSError:
        pass


def log_exception(exc: BaseException) -> None:
    try:
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
    except OSError:
        pass


def load_json(path: Path, default):
    if path.exists():
        with path.open(encoding="utf-8") as fh:
            return json.load(fh)
    return default


def save_json(path: Path, data) -> None:
    with path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)


def steam_libraries() -> list[Path]:
    """Return Steam library folders found on this machine (Windows only)."""
    roots: list[Path] = []
    if sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                roots.append(Path(winreg.QueryValueEx(key, "SteamPath")[0]))
        except OSError:
            pass
        roots += [Path(r"C:\Program Files (x86)\Steam"), Path(r"C:\Program Files\Steam")]
    libraries: list[Path] = []
    for root in roots:
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            text = vdf.read_text(encoding="utf-8", errors="ignore")
            libraries += [Path(p.replace("\\\\", "\\")) for p in re.findall(r'"path"\s+"([^"]+)"', text)]
        libraries.append(root)
    return list(dict.fromkeys(libraries))


def find_data_folder(explicit: str | None) -> Path:
    settings = load_json(SETTINGS_FILE, {})
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    if settings.get("game_path"):
        candidates.append(Path(settings["game_path"]))
    candidates += [lib / "steamapps" / "common" / GAME_FOLDER_NAME for lib in steam_libraries()]
    for cand in candidates:
        for folder in (cand, cand / DATA_FOLDER_NAME):
            if folder.name == DATA_FOLDER_NAME and folder.is_dir():
                settings["game_path"] = str(folder)
                save_json(SETTINGS_FILE, settings)
                return folder
    raise FileNotFoundError(
        "Папка игры не найдена. Укажите путь к Phasmophobia_Data, например:\n"
        r'  python catmod.py apply --game "D:\SteamLibrary\steamapps\common\Phasmophobia\Phasmophobia_Data"')


def asset_files(data: Path) -> list[Path]:
    files = [p for p in data.glob("*.assets") if p.is_file()]
    files += [p for p in data.glob("level*") if p.is_file() and p.suffix not in (".resS", ".resource")]
    return sorted(set(files))


def iter_textures(env):
    for obj in env.objects:
        if obj.type.name == "Texture2D":
            yield obj, obj.read()


def signature(path: Path) -> list:
    st = path.stat()
    return [st.st_size, int(st.st_mtime)]


# ---------------------------------------------------------------- image operations
def fit_image(img: Image.Image, size: tuple[int, int], mode: str, background=(0, 0, 0, 0)) -> Image.Image:
    w, h = size
    img = img.convert("RGBA")
    if mode == "stretch":
        return img.resize((w, h), Image.Resampling.LANCZOS)
    scale = (max if mode == "cover" else min)(w / img.width, h / img.height)
    rw, rh = max(1, round(img.width * scale)), max(1, round(img.height * scale))
    resized = img.resize((rw, rh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (w, h), background)
    if mode == "contain":
        canvas.alpha_composite(resized, ((w - rw) // 2, (h - rh) // 2))
    else:
        left, top = (rw - w) // 2, (rh - h) // 2
        canvas.alpha_composite(resized.crop((left, top, left + w, top + h)))
    return canvas


_PACK = None


def open_image(template: str, choice: dict) -> Image.Image:
    """Open a mod image from textures.zip, or from the textures folder if the pack is absent."""
    global _PACK
    rel = template.format(**choice)
    if TEXTURE_PACK.exists():
        if _PACK is None:
            _PACK = zipfile.ZipFile(TEXTURE_PACK)
        try:
            return Image.open(BytesIO(_PACK.read(rel)))
        except KeyError:
            raise FileNotFoundError(2, "missing", rel) from None
    return Image.open(TEXTURES / rel)


def op_place(base: Image.Image, op: dict, choice: dict) -> Image.Image:
    src = open_image(op["image"], choice).convert("RGBA")
    if op.get("rotate"):
        src = src.rotate(-op["rotate"], expand=True)
    x, y, w, h = op.get("rect") or (0, 0, base.width, base.height)
    patch = fit_image(src, (w, h), op.get("fit", "stretch"))
    out = base.copy()
    if op.get("mode", "composite") == "replace":
        out.paste(patch, (x, y))
    else:
        out.alpha_composite(patch, (x, y))
    return out


def op_fill(base: Image.Image, op: dict, choice: dict) -> Image.Image:
    arr = np.asarray(base).copy()
    color = op.get("color", "median")
    if color == "median":
        color = [int(v) for v in np.median(arr.reshape(-1, 4), axis=0)]
    rects = op.get("rects") or [[0, 0, base.width, base.height]]
    for x, y, w, h in rects:
        arr[y:y + h, x:x + w] = color
    return Image.fromarray(arr, "RGBA")


def op_recolor(base: Image.Image, op: dict, choice: dict) -> Image.Image:
    """Repaint with a colour field while keeping the original surface detail."""
    field = open_image(op["field"], choice).convert("RGBA").resize(base.size, Image.Resampling.BILINEAR)
    f = np.asarray(field).astype(np.float32)
    b = np.asarray(base).astype(np.float32)
    lum = b[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    radius = max(4, base.width // 100)
    blur = np.asarray(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))).astype(np.float32)
    detail = np.clip((lum + 4) / (blur + 4), 0.55, 1.5) ** float(op.get("detail", 1.0))
    painted = np.clip(f[..., :3] * detail[..., None], 0, 255)
    a = (f[..., 3:4] / 255.0) * float(op.get("strength", 1.0))
    out = b.copy()
    out[..., :3] = b[..., :3] * (1 - a) + painted * a
    return Image.fromarray(out.astype(np.uint8), "RGBA")


OPS = {"place": op_place, "fill": op_fill, "recolor": op_recolor}


def build_texture(original: Image.Image, slot: dict, choice: dict) -> Image.Image:
    img = original.convert("RGBA")
    for op in slot["ops"]:
        img = OPS[op["op"]](img, op, choice)
    if slot.get("keep_alpha"):
        img.putalpha(original.convert("RGBA").getchannel("A"))
    return img


def write_texture(tex, img: Image.Image) -> str:
    fmt = TextureFormat(tex.m_TextureFormat)
    mips = tex.m_MipCount or 1
    target = fmt if fmt in ENCODABLE else TextureFormat.RGBA32
    try:
        tex.set_image(img, target_format=target, mipmap_count=mips)
    except Exception:  # noqa: BLE001
        target = TextureFormat.RGBA32
        tex.set_image(img, target_format=target, mipmap_count=mips)
    tex.save()
    return target.name


# ---------------------------------------------------------------- choice
def make_choice(args, settings: dict) -> dict:
    saved = settings.get("styles", {})
    explicit = dict(getattr(args, "styles", None) or {})
    for pair in getattr(args, "item_style", None) or []:
        key, _, value = pair.partition("=")
        if key in ITEMS and value.upper() in STYLES:
            explicit[key] = value.upper()
    style = getattr(args, "style", None)
    items_style = getattr(args, "items_style", None)
    styles = {}
    for key in ITEMS:
        fallback = style if key == "tarot" else (items_style or style)
        styles[key] = explicit.get(key) or fallback or saved.get(key) or settings.get("style") or "A"
    edition = getattr(args, "edition", None)
    if edition == "newyear":
        season, deck = "newyear", "classic"
    elif edition in ("classic", "costume"):
        season, deck = "regular", edition
    else:
        deck = getattr(args, "deck", None) or settings.get("deck", "classic")
        season = getattr(args, "season", None) or settings.get("season", "regular")
    choice = {"deck": deck, "season": season, "styles": styles}
    choice["tarot_set"] = "newyear" if choice["season"] == "newyear" else choice["deck"]
    choice.update({f"style_{k}": v for k, v in styles.items()})
    choice["style"], choice["items_style"] = styles["tarot"], styles["ouija"]
    return choice


def describe_styles(styles: dict) -> str:
    if len(set(styles.values())) == 1:
        code = next(iter(styles.values()))
        return f"все предметы в стиле {NUMBER_BY_STYLE[code]} ({STYLES[code]})"
    return "; ".join(f"{ITEMS[k]}: {NUMBER_BY_STYLE[v]}" for k, v in styles.items())


def active_slots(mapping: dict, choice: dict) -> list[dict]:
    groups = set(choice.get("groups") or ["tarot", "ouija", "summon", "items3d"])
    return [s for s in mapping["slots"] if s.get("texture") and s.get("group", "other") in groups]


# ---------------------------------------------------------------- scan
def cmd_scan(args) -> None:
    data = find_data_folder(args.game)
    keywords = [k.lower() for k in (args.keywords or DEFAULT_KEYWORDS)]
    SCAN_DIR.mkdir(exist_ok=True)
    rows = []
    for path in asset_files(data):
        log(f"Сканирование {path.name} ...")
        try:
            env = UnityPy.load(str(path))
        except Exception as exc:  # noqa: BLE001
            log(f"  пропущен: {exc}")
            continue
        for obj, tex in iter_textures(env):
            name = tex.m_Name or ""
            match = any(k in name.lower() for k in keywords)
            if not (match or args.all):
                continue
            rows.append([path.name, obj.path_id, name, tex.m_Width, tex.m_Height,
                         TextureFormat(tex.m_TextureFormat).name, "yes" if match else ""])
            if match and not args.no_export:
                try:
                    safe = re.sub(r"[^\w\-. ]", "_", name)[:80]
                    tex.image.save(SCAN_DIR / f"{safe}__{path.stem}_{obj.path_id}.png")
                except Exception as exc:  # noqa: BLE001
                    log(f"  не удалось выгрузить {name}: {exc}")
    report = SCAN_DIR / "scan_report.csv"
    with report.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["file", "path_id", "name", "width", "height", "format", "keyword_match"])
        writer.writerows(rows)
    log(f"\nНайдено текстур: {len(rows)}. Отчёт: {report}")


# ---------------------------------------------------------------- apply
def game_running() -> bool:
    if not sys.platform.startswith("win"):
        return False
    try:
        import subprocess
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Phasmophobia.exe", "/NH"],
                             capture_output=True, text=True, timeout=15).stdout
        return "phasmophobia.exe" in out.lower()
    except Exception:  # noqa: BLE001
        return False


def file_locked(path: Path) -> bool:
    """Check that the file can be opened for writing without changing it."""
    make_writable(path)
    try:
        with open(path, "r+b"):
            return False
    except OSError:
        return True


def check_files_free(paths: list[Path]) -> bool:
    if game_running():
        log("\nPhasmophobia сейчас запущена. Закройте игру полностью и повторите установку.")
        return False
    locked = [p.name for p in paths if p.exists() and file_locked(p)]
    if locked:
        log("\nФайлы игры заняты другой программой: " + ", ".join(locked))
        log("Закройте игру (и проверку файлов в Steam, если она идёт) и повторите установку.")
        return False
    return True


def make_writable(path: Path) -> None:
    try:
        os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
    except OSError:
        pass


def write_game_file(target: Path, data: bytes) -> None:
    """Write the modded file over the original. The original stays in the backup folder."""
    make_writable(target)
    target.write_bytes(data)


def cleanup_temp(data: Path) -> None:
    for tmp in data.glob("*.catmod_tmp"):
        try:
            tmp.unlink()
        except OSError:
            pass


def prepare_file(path: Path, data: Path, settings: dict) -> None:
    """Make sure the game file is original before modifying it and keep a backup."""
    rel = str(path.relative_to(data))
    backup = BACKUP_DIR / rel
    written = settings.setdefault("written", {})
    if backup.exists() and written.get(rel) == signature(path):
        shutil.copy2(backup, path)          # our modified copy: start again from the original
    elif backup.exists():
        log(f"  {path.name} обновлён игрой, создаётся новая резервная копия")
        shutil.copy2(path, backup)
    else:
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)
        log(f"  резервная копия: {path.name}")


def cmd_apply(args) -> None:
    data = find_data_folder(args.game)
    mapping = load_json(MAPPING_FILE, None)
    if mapping is None:
        raise FileNotFoundError("Не найден mapping.json")
    settings = load_json(SETTINGS_FILE, {})
    choice = make_choice(args, settings)
    log(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} установка ---")
    settings.update({k: choice[k] for k in ("deck", "season", "styles")})
    settings.pop("style", None); settings.pop("items_style", None)
    save_json(SETTINGS_FILE, settings)
    edition_label = EDITION_LABELS.get(choice["tarot_set"], choice["tarot_set"])
    log(f"\nВерсия: {edition_label}. Стили: {describe_styles(choice['styles'])}")

    slots = active_slots(mapping, choice)
    by_file: dict[str, list[dict]] = {}
    for slot in slots:
        by_file.setdefault(slot["file"], []).append(slot)
    cleanup_temp(data)
    if not check_files_free([data / name for name in by_file]):
        return

    done = set()
    for file_name, file_slots in by_file.items():
        path = data / file_name
        if not path.exists():
            log(f"Файл игры не найден: {file_name}")
            continue
        log(f"Обработка {file_name} ...")
        prepare_file(path, data, settings)
        env = UnityPy.load(str(path))
        wanted = {s["texture"]: s for s in file_slots}
        changed = False
        for _, tex in iter_textures(env):
            slot = wanted.get(tex.m_Name)
            if slot is None or slot["id"] in done:
                continue
            if (tex.m_Width, tex.m_Height) != tuple(slot.get("size", (tex.m_Width, tex.m_Height))):
                log(f"  {tex.m_Name}: размер изменился после обновления игры, пропущено")
                continue
            try:
                img = build_texture(tex.image, slot, choice)
            except FileNotFoundError as exc:
                log(f"  {slot['id']}: нет файла {exc.filename}")
                continue
            fmt = write_texture(tex, img)
            log(f"  {slot['title']}: готово ({fmt})")
            done.add(slot["id"])
            changed = True
        if changed:
            try:
                write_game_file(path, env.file.save())
            except OSError as exc:
                log_exception(exc)
                log(f"\nНе удалось записать {file_name}: {exc}")
                log("Подробности сохранены в catmod.log. Оригинал можно вернуть пунктом «Вернуть оригинальные текстуры».")
                return
            settings.setdefault("written", {})[file_name] = signature(path)
            save_json(SETTINGS_FILE, settings)
    for slot in slots:
        if slot["id"] not in done:
            log(f"Не найдено в файлах игры: {slot['title']} ({slot['texture']})")
    log("\nГотово. Запустите игру и проверьте предметы.")


# ---------------------------------------------------------------- restore
def cmd_restore(args) -> None:
    data = find_data_folder(args.game)
    settings = load_json(SETTINGS_FILE, {})
    if not BACKUP_DIR.exists() or not any(p.is_file() for p in BACKUP_DIR.rglob("*")):
        log("Резервных копий нет: игра не изменялась.")
        return
    cleanup_temp(data)
    if not check_files_free([data / p.relative_to(BACKUP_DIR) for p in BACKUP_DIR.rglob("*") if p.is_file()]):
        return
    for src in BACKUP_DIR.rglob("*"):
        if src.is_file():
            dst = data / src.relative_to(BACKUP_DIR)
            make_writable(dst)
            shutil.copy2(src, dst)
            log(f"Восстановлено: {dst.name}")
    settings["written"] = {}
    save_json(SETTINGS_FILE, settings)
    log("Оригинальные текстуры возвращены.")


# ---------------------------------------------------------------- preview
def cmd_preview(args) -> None:
    """Build modded textures from PNG exports in the scan folder, without touching the game."""
    mapping = load_json(MAPPING_FILE, {"slots": []})
    choice = make_choice(args, load_json(SETTINGS_FILE, {}))
    PREVIEW_DIR.mkdir(exist_ok=True)
    for slot in active_slots(mapping, choice):
        found = sorted(SCAN_DIR.glob(f"{slot['texture']}__*.png"))
        if not found:
            log(f"Нет превью оригинала: {slot['texture']}")
            continue
        img = build_texture(Image.open(found[0]), slot, choice)
        img.save(PREVIEW_DIR / f"{slot['id']}.png")
        log(f"Превью: {slot['id']}")


# ---------------------------------------------------------------- menu
def ask(prompt: str, options: dict[str, str], default: str) -> str:
    log(prompt)
    for key, label in options.items():
        log(f"  {key}) {label}")
    while True:
        value = input(f"Выбор [{default}]: ").strip().upper() or default
        if value in options:
            return value
        log(f"Нет такого варианта, введите один из: {', '.join(options)}")


def menu() -> None:
    while True:
        log("\n=== Кошачий мод для Phasmophobia ===")
        action = ask("Что сделать?", {"1": "Установить мод", "2": "Вернуть оригинальные текстуры",
                                      "3": "Сканировать текстуры игры", "0": "Выход"}, "1")
        ns = argparse.Namespace(game=None, edition=None, deck=None, style=None, items_style=None, season=None,
                                styles=None, item_style=None, keywords=None, all=False, no_export=False)
        try:
            if action == "1":
                _, ns.season, ns.deck = EDITIONS[ask("Версия:", {k: v[0] for k, v in EDITIONS.items()}, "1")]
                mode = ask("Стили:", {"1": "Один стиль для всех предметов", "2": "Выбрать стиль для каждого предмета"}, "1")
                if mode == "1":
                    code = STYLE_BY_NUMBER[ask("Стиль:", STYLE_MENU, "1")]
                    ns.styles = {k: code for k in ITEMS}
                else:
                    ns.styles, last = {}, "1"
                    for key, title in ITEMS.items():
                        last = ask(f"Стиль: {title}", STYLE_MENU, last)
                        ns.styles[key] = STYLE_BY_NUMBER[last]
                cmd_apply(ns)
            elif action == "2":
                cmd_restore(ns)
            elif action == "3":
                cmd_scan(ns)
            else:
                return
        except PermissionError as exc:
            log_exception(exc)
            log(f"\nОшибка доступа к файлам: {exc}\nПодробности сохранены в catmod.log.")
        except FileNotFoundError as exc:
            log_exception(exc)
            log(f"\nОшибка: {exc}")
        except Exception as exc:  # noqa: BLE001
            log_exception(exc)
            log(f"\nНепредвиденная ошибка: {exc!r}\nПодробности сохранены в catmod.log.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Кошачий мод для Phasmophobia")
    sub = parser.add_subparsers(dest="cmd")
    p_apply = sub.add_parser("apply", help="установить мод")
    p_prev = sub.add_parser("preview", help="собрать превью текстур без изменения игры")
    for p in (p_apply, p_prev):
        p.add_argument("--game")
        p.add_argument("--edition", choices=["classic", "costume", "newyear"],
                       help="версия: classic (стандарт), costume (в уникальных костюмах), newyear (новогодние костюмы)")
        p.add_argument("--deck", choices=["classic", "costume"])
        p.add_argument("--style", choices=list("ABCD"))
        p.add_argument("--items-style", choices=list("ABCD"))
        p.add_argument("--season", choices=["regular", "newyear"])
        p.add_argument("--item-style", action="append", metavar="ПРЕДМЕТ=СТИЛЬ",
                       help="стиль отдельного предмета, например mirror=D (tarot, ouija, summon, mirror, voodoo, paw, music)")
    p_restore = sub.add_parser("restore", help="вернуть оригинальные текстуры")
    p_restore.add_argument("--game")
    p_scan = sub.add_parser("scan", help="найти текстуры предметов")
    p_scan.add_argument("--game"); p_scan.add_argument("--keywords", nargs="*")
    p_scan.add_argument("--all", action="store_true", help="перечислить все текстуры")
    p_scan.add_argument("--no-export", action="store_true", help="не сохранять превью")
    args = parser.parse_args()
    if args.cmd is None:
        menu()
    else:
        {"scan": cmd_scan, "apply": cmd_apply, "restore": cmd_restore, "preview": cmd_preview}[args.cmd](args)


if __name__ == "__main__":
    main()
