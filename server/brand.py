#!/usr/bin/env python3
"""Bake the BRM View mark into a CortenDesk 1.24.0 tree.

Paths are the ones in ghcr.io/marcpope/cortendesk:1.24.0 (tag v1.24.0),
under /app. Every expected path and every replaced string must be present;
a missing file or a drifted string aborts the image build.

Accent colours, chosen so each role clears WCAG AA on the surfaces it sits on:

* #0A3059 navy fill on light pages (white label 13.3:1). Navy on #0b0f14 is
  1.4:1, so it is not used as a dark-theme fill.
* #1D6FD6 fill on dark pages (white label 4.9:1, shape against #0b0f14 3.9:1).
* #5AA0EA text on #131a22 / #0b0f14 (6.4:1 and 7.0:1). #1D6FD6 as text on
  #131a22 is only 3.6:1.
* #023E83 text and pressed fill on light pages (10.4:1 on white).
* Teal #017062 and green #23884B stay in the logo artwork and in the login
  glow. Status green/teal tokens are left alone: they are success/online,
  and white-on-#23884B is under 4.5:1.
"""

import base64
import html
import json
import os
import struct
import sys
from pathlib import Path

from PIL import Image

APP = Path(os.environ.get("BRAND_APP", "/app"))
SRC = Path(os.environ.get("BRAND_SRC", "/tmp/brand"))

# Text blue on the dark shell. See the module note.
INK_ON_DARK = "#5AA0EA"
FILL_ON_DARK = "#1D6FD6"
FILL_ON_LIGHT = "#0A3059"
INK_ON_LIGHT = "#023E83"

# Installers baked into the /login page and into /suporte.html. Change a URL
# here, or set the matching BRM_DOWNLOAD_* variable when building the image
# (the ARG lines in server/Dockerfile). Both pages are generated from these
# values; suporte.html only keeps a marker, so it does not have to repeat the
# current URL. Leave URL_IOS empty for the "Em breve · TestFlight" pill; an
# https URL turns that pill into a link. A Play Store URL (play.google.com)
# swaps the Android note to "Play Store", and an App Store URL
# (apps.apple.com) swaps the iOS note to "App Store".
URL_WINDOWS_X64 = "https://github.com/RODRIKETU/brmview/releases/download/desktop/BRMView-1.5.5-75-windows-x86_64.exe"
URL_WINDOWS_ARM64 = "https://github.com/RODRIKETU/brmview/releases/download/desktop/BRMView-1.5.5-75-windows-aarch64.exe"
URL_MACOS_ARM64 = "https://github.com/RODRIKETU/brmview/releases/download/desktop/BRMView-1.5.5-75-macos-aarch64.dmg"
URL_MACOS_X64 = "https://github.com/RODRIKETU/brmview/releases/download/desktop/BRMView-1.5.5-75-macos-x86_64.dmg"
URL_LINUX_DEB = "https://github.com/RODRIKETU/brmview/releases/download/desktop/BRMView-1.5.5-75-linux-x86_64.deb"
URL_ANDROID = "https://github.com/RODRIKETU/brmview/releases/download/mobile/BRMView-1.5.5-75-android-universal.apk"
URL_DESKTOP_ALL = "/download.html"
URL_IOS = ""


def die(message):
    print(f"brand: {message}", file=sys.stderr)
    raise SystemExit(1)


def require_file(path):
    if not path.is_file():
        die(f"missing {path}")
    return path


def require_dir(path):
    if not path.is_dir():
        die(f"missing directory {path}")
    return path


def read_text(path):
    require_file(path)
    return path.read_text(encoding="utf-8")


def replace_exact(path, old, new, count):
    file = require_file(path)
    text = file.read_text(encoding="utf-8")
    found = text.count(old)
    if found != count:
        die(f"{path}: expected {count} of {old!r}, found {found}")
    file.write_text(text.replace(old, new), encoding="utf-8")


def trim(img, pad):
    mask = img.getchannel("A").point(lambda a: 255 if a > 16 else 0)
    box = mask.getbbox()
    if not box:
        die("artwork has no visible pixels")
    cropped = img.crop(box)
    if pad <= 0:
        return cropped
    canvas = Image.new("RGBA", (cropped.width + pad * 2, cropped.height + pad * 2), (0, 0, 0, 0))
    canvas.paste(cropped, (pad, pad), cropped)
    return canvas


def assert_symbol(img):
    if img.mode != "RGBA" or img.width < 64 or abs(img.width - img.height) > img.width * 0.2:
        die(f"icon.png is not a square RGBA symbol ({img.mode} {img.size})")


def assert_white_lettering(img):
    sample = img.resize((120, 100), Image.Resampling.BOX)
    raw = sample.tobytes()
    white = 0
    for offset in range(0, len(raw), 4):
        r, g, b, a = raw[offset:offset + 4]
        if a > 200 and r > 230 and g > 230 and b > 230:
            white += 1
    if white < 30:
        die("logo-brm-light.png has no white lettering; refusing to use it as the dark-sidebar logo")


def png_bytes(img):
    from io import BytesIO

    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def svg_wrapped(png, width, height, x, y, iw, ih):
    encoded = base64.b64encode(png).decode("ascii")
    href = f"data:image/png;base64,{encoded}"
    if len(encoded) < 1000:
        die("refusing to write an empty logo svg")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">\n'
        f'  <image x="{x}" y="{y}" width="{iw}" height="{ih}" href="{href}" xlink:href="{href}"/>\n'
        "</svg>\n"
    )


def write_ico(symbol, path):
    sizes = [16, 24, 32, 48, 64, 128, 256]
    base = symbol.resize((256, 256), Image.Resampling.LANCZOS)
    base.save(path, format="ICO", sizes=[(size, size) for size in sizes])
    data = path.read_bytes()
    if len(data) < 22 or data[0:4] != b"\x00\x00\x01\x00":
        die(f"{path} is not an ICO")
    count = struct.unpack_from("<H", data, 4)[0]
    widths = []
    for index in range(count):
        entry = 6 + index * 16
        if entry + 16 > len(data):
            die(f"{path} ICO directory is truncated")
        width = data[entry] or 256
        widths.append(width)
    missing = [size for size in (16, 32, 48, 256) if size not in widths]
    if missing or count < 4:
        die(f"{path} is not a multi-size ICO (count={count}, widths={widths}, missing={missing})")


def write_logos():
    icon = Image.open(require_file(SRC / "icon.png")).convert("RGBA")
    wide_src = Image.open(require_file(SRC / "logo-brm-light.png")).convert("RGBA")
    mark_src = Image.open(require_file(SRC / "logo-brm.png")).convert("RGBA")
    assert_symbol(icon)
    assert_white_lettering(wide_src)
    if mark_src.size != wide_src.size:
        die("logo-brm.png and logo-brm-light.png are not the same canvas")

    # 256px is about 4× the 60px login mark, so it stays sharp on a phone display.
    symbol = icon.resize((256, 256), Image.Resampling.LANCZOS)
    small = svg_wrapped(png_bytes(symbol), 88, 88, 4, 4, 80, 80)
    small_path = require_file(APP / "public/assets/images/cortendesk-sm.svg")
    small_path.write_text(small, encoding="utf-8")

    wide = trim(wide_src, pad=8)
    wide_png = png_bytes(wide)
    wide_path = require_file(APP / "public/assets/images/cortendesk-logo-light.svg")
    wide_path.write_text(svg_wrapped(wide_png, wide.width, wide.height, 0, 0, wide.width, wide.height), encoding="utf-8")
    if wide.width <= wide.height:
        die("wide logo is not wider than it is tall")

    logo = icon.resize((256, 256), Image.Resampling.LANCZOS)
    logo_path = require_file(APP / "public/rdclient/logo.png")
    logo.save(logo_path, format="PNG", optimize=True)
    write_ico(icon, require_file(APP / "public/favicon.ico"))


def write_manifest():
    path = require_file(APP / "public/rdclient/manifest.webmanifest")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        die(f"{path} is not JSON ({exc})")
    if "icons" not in data or "display" not in data:
        die(f"{path} is not the web client manifest")
    data["name"] = "BRM View"
    data["short_name"] = "BRM View Web Client"
    data["theme_color"] = "#0A3059"
    data["background_color"] = "#0A3059"
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def recolor_console_css():
    path = APP / "public/assets/css/cortendesk.css"
    replace_exact(
        path,
        "    --rd-accent: #e2652e;          /* the brand rust orange \u2014 do not drift  */\n"
        "    --rd-accent-rgb: 226, 101, 46;\n"
        "    --rd-accent-soft: rgba(226, 101, 46, 0.14);\n"
        "    --rd-accent-ink: #e2652e;      /* accent as TEXT (darkened in light)    */\n"
        "    --rd-accent-hover: #c9541f;    /* pressed / hovered accent fill         */\n",
        "    --rd-accent: #1D6FD6;          /* BRM blue fill; white label stays AA on dark */\n"
        "    --rd-accent-rgb: 29, 111, 214;\n"
        "    --rd-accent-soft: rgba(29, 111, 214, 0.16);\n"
        "    --rd-accent-ink: #5AA0EA;      /* text on #0b0f14 / #131a22 (AA)        */\n"
        "    --rd-accent-ink-rgb: 90, 160, 234;\n"
        "    --rd-accent-hover: #023E83;    /* pressed fill; white label stays AA    */\n",
        1,
    )
    replace_exact(
        path,
        "    --rd-shell-accent: var(--rd-accent);\n"
        "    --rd-shell-accent-soft: var(--rd-accent-soft);\n",
        "    --rd-shell-accent: #5AA0EA;\n"
        "    --rd-shell-accent-soft: rgba(90, 160, 234, 0.18);\n",
        1,
    )
    replace_exact(
        path,
        "    --rd-accent-soft: rgba(226, 101, 46, 0.12);\n"
        "    --rd-accent-ink: #b44a18;\n"
        "    --rd-accent-hover: #c4551f;\n",
        "    --rd-accent: #0A3059;\n"
        "    --rd-accent-rgb: 10, 48, 89;\n"
        "    --rd-accent-soft: rgba(10, 48, 89, 0.12);\n"
        "    --rd-accent-ink: #023E83;\n"
        "    --rd-accent-ink-rgb: 2, 62, 131;\n"
        "    --rd-accent-hover: #023E83;\n",
        1,
    )
    replace_exact(
        path,
        "    --rd-shell-accent: #e2652e;\n"
        "    --rd-shell-accent-soft: rgba(226, 101, 46, 0.16);\n",
        "    --rd-shell-accent: #5AA0EA;\n"
        "    --rd-shell-accent-soft: rgba(90, 160, 234, 0.18);\n",
        1,
    )
    replace_exact(
        path,
        "    filter: drop-shadow(0 6px 16px rgba(201, 83, 31, 0.45));\n",
        "    filter: drop-shadow(0 6px 16px rgba(29, 111, 214, 0.45)) drop-shadow(0 2px 8px rgba(35, 136, 75, 0.40));\n",
        1,
    )
    replace_exact(path, "    color: #e2652e;\n", "    color: #5AA0EA;\n", 1)
    # Bootstrap paints <a> from the RGB tokens. Those stayed on the fill
    # (#1D6FD6 on #131a22 is 3.6:1). Hover fill stays the darker blue so white
    # button labels keep their contrast.
    replace_exact(
        path,
        "    --bs-link-color-rgb: var(--rd-accent-rgb);\n"
        "    --bs-link-hover-color: var(--rd-accent-hover);\n"
        "    --bs-link-hover-color-rgb: var(--rd-accent-rgb);\n",
        "    --bs-link-color-rgb: var(--rd-accent-ink-rgb);\n"
        "    --bs-link-hover-color: var(--rd-accent-ink);\n"
        "    --bs-link-hover-color-rgb: var(--rd-accent-ink-rgb);\n",
        1,
    )
    replace_exact(path, "orange glow", "blue glow", 1)
    text = read_text(path)
    for leftover in ("#e2652e", "#c9541f", "#c4551f", "#b44a18", "226, 101, 46", "201, 83, 31"):
        if leftover.lower() in text.lower():
            die(f"cortendesk.css still contains {leftover}")
    for required in (FILL_ON_DARK, FILL_ON_LIGHT, INK_ON_DARK, INK_ON_LIGHT, "90, 160, 234", "2, 62, 131", "35, 136, 75"):
        if required not in text:
            die(f"cortendesk.css is missing {required}")
    if "--bs-link-color-rgb: var(--rd-accent-rgb)" in text or "--bs-link-hover-color-rgb: var(--rd-accent-rgb)" in text:
        die("link RGB tokens still follow the fill colour")


def retarget_text_accent(text):
    """Point color:var(--rd-accent) at the ink token. Leave fills alone."""
    needle = "color:var(--rd-accent)"
    parts = []
    start = 0
    found = 0
    while True:
        at = text.find(needle, start)
        if at < 0:
            parts.append(text[start:])
            break
        end = at + len(needle)
        if end < len(text) and text[end] == "-":
            parts.append(text[start:end])
            start = end
            continue
        parts.append(text[start:at])
        parts.append("color:var(--rd-accent-ink)")
        found += 1
        start = end
    return "".join(parts), found


def exact_var_uses(text, needle):
    found = 0
    start = 0
    while True:
        at = text.find(needle, start)
        if at < 0:
            return found
        end = at + len(needle)
        if end >= len(text) or text[end] != "-":
            found += 1
        start = end


def recolor_webclient_css():
    path = APP / "public/rdclient/app.css"
    replace_exact(path, "#e2652e", FILL_ON_DARK, 1)
    replace_exact(path, "#c9531f", INK_ON_LIGHT, 4)
    replace_exact(path, "#e77e42", FILL_ON_DARK, 5)
    replace_exact(path, "#d35a24", INK_ON_LIGHT, 1)
    replace_exact(path, "#b74a1a", FILL_ON_LIGHT, 1)
    replace_exact(path, "rgba(201,83,31,.4)", "rgba(29,111,214,.45)", 1)
    # Fills stay #1D6FD6 / #023E83. Text (wordmark, scale readout, file title)
    # uses the ink, which clears AA on the dark client surfaces.
    replace_exact(path, "--rd-accent: #1D6FD6;", "--rd-accent: #1D6FD6;--rd-accent-ink:#5AA0EA;", 1)
    replace_exact(path, "--rd-accent: #023E83;", "--rd-accent: #023E83;--rd-accent-ink:#023E83;", 1)
    file = require_file(path)
    text = file.read_text(encoding="utf-8")
    fills = exact_var_uses(text, "background:var(--rd-accent)")
    text, texts = retarget_text_accent(text)
    if texts != 41:
        die(f"app.css: expected 41 text uses of --rd-accent, found {texts}")
    if exact_var_uses(text, "background:var(--rd-accent)") != fills or fills < 1:
        die("app.css button fills changed while recolouring text")
    if exact_var_uses(text, "color:var(--rd-accent)") != 0:
        die("app.css still colours text with the fill accent")
    file.write_text(text, encoding="utf-8")
    text = read_text(path)
    for leftover in ("#e2652e", "#c9531f", "#e77e42", "#d35a24", "#b74a1a", "201,83,31"):
        if leftover.lower() in text.lower():
            die(f"app.css still contains {leftover}")
    if "--rd-accent: #1D6FD6;" not in text or "--rd-accent-ink:#5AA0EA;" not in text:
        die("app.css dark fill was lightened")


def rename_visible_brand():
    auth = sorted(require_dir(APP / "resources/views/auth").glob("*.blade.php"))
    if len(auth) < 5:
        die(f"expected the auth views, found {len(auth)}")
    for view in auth:
        replace_exact(view, 'alt="CortenDesk"', 'alt="BRM View"', 1)
        replace_exact(view, "Corten<span>Desk</span>", "BRM <span>View</span>", 1)

    replace_exact(
        APP / "resources/views/webclient.blade.php",
        "CortenDesk {{ __('common.web_client') }}",
        "BRM View {{ __('common.web_client') }}",
        1,
    )
    replace_exact(
        APP / "resources/views/webclient.blade.php",
        '<meta name="apple-mobile-web-app-title" content="CortenDesk">',
        '<meta name="apple-mobile-web-app-title" content="BRM View">',
        1,
    )
    replace_exact(
        APP / "resources/views/webclient.blade.php",
        '<meta name="theme-color" content="#000000">',
        '<meta name="theme-color" content="#0A3059">',
        1,
    )
    replace_exact(APP / "resources/views/share.blade.php", "\u2014 CortenDesk", "\u2014 BRM View", 2)
    replace_exact(
        APP / "resources/views/layouts/guest.blade.php",
        'href="https://cortendesk.com/"',
        'href="https://brmbrasil.com/"',
        1,
    )
    replace_exact(
        APP / "resources/views/layouts/app.blade.php",
        'content="CortenDesk \u2014 self-hosted RustDesk server console"',
        'content="BRM View \u2014 console de acesso remoto BRM Brasil"',
        1,
    )
    replace_exact(
        APP / "resources/views/layouts/app.blade.php",
        '">CortenDesk</a>',
        '">BRM View</a>',
        1,
    )
    replace_exact(
        APP / "resources/views/layouts/partials/about-modal.blade.php",
        'id="rd-about-title">CortenDesk</h5>',
        'id="rd-about-title">BRM View</h5>',
        1,
    )
    replace_exact(APP / "resources/views/layouts/partials/sidebar.blade.php", 'alt="CortenDesk"', 'alt="BRM View"', 2)
    replace_exact(APP / "resources/views/layouts/partials/topbar.blade.php", 'alt="CortenDesk"', 'alt="BRM View"', 1)

    app_js = APP / "public/rdclient/app.js"
    replace_exact(app_js, 'alt="CortenDesk"', 'alt="BRM View"', 1)
    replace_exact(app_js, "Corten<span>Desk</span>", "BRM <span>View</span>", 2)
    replace_exact(app_js, "CortenDesk", "BRM View", 2)
    if "CortenDesk" in read_text(app_js):
        die("app.js still contains CortenDesk")

    en = {
        "'about_copyright' => '\u00a9:year CortenDesk by :author'": "'about_copyright' => '\u00a9:year BRM View \u00b7 BRM Brasil'",
        "'about_cortendesk' => 'About CortenDesk'": "'about_cortendesk' => 'About BRM View'",
        "'auth_footer' => '\u00a9:year CortenDesk. An OSS RustDesk Pro Compatible Console'": "'auth_footer' => '\u00a9:year BRM View \u00b7 BRM Brasil'",
        "'cortendesk_compares_running_version_agai' => 'CortenDesk compares the running version against the latest published release.'": "'cortendesk_compares_running_version_agai' => 'BRM View compares the running version against the latest published release.'",
        "'sponsor_cortendesk' => 'Sponsor CortenDesk'": "'sponsor_cortendesk' => 'Sponsor BRM View'",
        "'sponsor_cortendesk_title' => 'Support CortenDesk (opens in a new tab)'": "'sponsor_cortendesk_title' => 'Support BRM View (opens in a new tab)'",
    }
    pt = {
        "'about_copyright' => '\u00a9:year CortenDesk por :author'": "'about_copyright' => '\u00a9:year BRM View \u00b7 BRM Brasil'",
        "'about_cortendesk' => 'Sobre o CortenDesk'": "'about_cortendesk' => 'Sobre o BRM View'",
        "'auth_footer' => '\u00a9:year CortenDesk. Um console de c\u00f3digo aberto compat\u00edvel com o RustDesk Pro'": "'auth_footer' => '\u00a9:year BRM View \u00b7 BRM Brasil'",
        "'cortendesk_compares_running_version_agai' => 'O CortenDesk compara a vers\u00e3o em execu\u00e7\u00e3o com a vers\u00e3o mais recente publicada.'": "'cortendesk_compares_running_version_agai' => 'O BRM View compara a vers\u00e3o em execu\u00e7\u00e3o com a vers\u00e3o mais recente publicada.'",
        "'sponsor_cortendesk' => 'Apoiar o CortenDesk'": "'sponsor_cortendesk' => 'Apoiar o BRM View'",
        "'sponsor_cortendesk_title' => 'Apoie o CortenDesk (abre em uma nova aba)'": "'sponsor_cortendesk_title' => 'Apoie o BRM View (abre em uma nova aba)'",
    }
    for locale, pairs in (("en", en), ("pt_BR", pt)):
        path = APP / "lang" / locale / "nav.php"
        for old, new in pairs.items():
            replace_exact(path, old, new, 1)
        if "CortenDesk" in read_text(path):
            die(f"{path} still contains CortenDesk")


def _download_url(env_name, default, site_path=False):
    raw = os.environ.get(env_name)
    chosen = default if raw is None or not raw.strip() else raw.strip()
    if not chosen:
        return ""
    if len(chosen) > 500 or any(char in chosen for char in " \t\r\n\"'<>@${}`\\{}"):
        die(f"{env_name} must be a plain https URL or a site path")
    if chosen.startswith("https://"):
        return chosen
    if site_path and chosen.startswith("/") and ".." not in chosen and "//" not in chosen:
        return chosen
    die(f"{env_name} must be a plain https URL or a site path")


def _resolved_downloads():
    return {
        "windows": _download_url("BRM_DOWNLOAD_WINDOWS_X64", URL_WINDOWS_X64),
        "windows_arm": _download_url("BRM_DOWNLOAD_WINDOWS_ARM64", URL_WINDOWS_ARM64),
        "mac_arm": _download_url("BRM_DOWNLOAD_MACOS_ARM64", URL_MACOS_ARM64),
        "mac_x64": _download_url("BRM_DOWNLOAD_MACOS_X64", URL_MACOS_X64),
        "linux": _download_url("BRM_DOWNLOAD_LINUX_DEB", URL_LINUX_DEB),
        "android": _download_url("BRM_DOWNLOAD_ANDROID", URL_ANDROID),
        "all": _download_url("BRM_DOWNLOAD_DESKTOP_ALL", URL_DESKTOP_ALL, site_path=True),
        "ios": _download_url("BRM_DOWNLOAD_IOS", URL_IOS),
    }


def _svg(path, rule=""):
    rule_attr = f' fill-rule="{rule}"' if rule else ""
    return (
        '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
        f'<path fill="currentColor"{rule_attr} d="{path}"/>'
        "</svg>"
    )


# Inset so the four panes don't bleed to the edge of the 22px slot.
ICON_WINDOWS = _svg(
    "M1.7 1.7h9.7v9.7H1.7V1.7zm10.9 0h9.7v9.7h-9.7V1.7z"
    "M1.7 12.6h9.7v9.7H1.7v-9.7zm10.9 0h9.7v9.7h-9.7v-9.7z"
)
ICON_APPLE = _svg(
    "M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103"
    " 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987"
    " 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221"
    "-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61"
    " 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338"
    "-1.273 3.714 1.338.104 2.715-.688 3.559-1.701"
)
ICON_LINUX = (
    '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    '<ellipse cx="8.4" cy="21.1" rx="2.35" ry="1.25" fill="currentColor"/>'
    '<ellipse cx="15.6" cy="21.1" rx="2.35" ry="1.25" fill="currentColor"/>'
    '<ellipse cx="12" cy="13.1" rx="5.3" ry="5.9" fill="currentColor"/>'
    '<circle cx="12" cy="6.2" r="3.5" fill="currentColor"/>'
    '<path fill="currentColor" d="M14.1 7.2 16.8 8 14.1 8.8z"/>'
    '<ellipse class="brm-hole" cx="12" cy="14.2" rx="2.85" ry="3.15" fill="var(--rd-surface-2)"/>'
    '<circle class="brm-hole" cx="10.6" cy="5.55" r="1" fill="var(--rd-surface-2)"/>'
    '<circle class="brm-hole" cx="13.4" cy="5.55" r="1" fill="var(--rd-surface-2)"/>'
    "</svg>"
)
ICON_ANDROID = _svg(
    "M17.6 9.48 19.44 6.3c.16-.31.04-.69-.26-.85a.637.637 0 0 0-.83.22l-1.88 3.24a11.46 11.46 0 0 0-8.94 0"
    "L5.65 5.67c-.19-.28-.58-.38-.87-.2-.28.18-.37.54-.22.83L6.4 9.48A10.78 10.78 0 0 0 1 18h22"
    "a10.78 10.78 0 0 0-5.4-8.52zM7 15.25a1.25 1.25 0 1 1 0-2.5 1.25 1.25 0 0 1 0 2.5zm10 0"
    "a1.25 1.25 0 1 1 0-2.5 1.25 1.25 0 0 1 0 2.5z",
    rule="evenodd",
)
ICON_IOS = _svg(
    "M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm1 3.2a.8.8 0 0 0-.8.8v9.6"
    "a.8.8 0 0 0 .8.8h6a.8.8 0 0 0 .8-.8V6a.8.8 0 0 0-.8-.8H9zm3 12.15a1.05 1.05 0 1 0 .01 0z",
    rule="evenodd",
)
ICON_DOWNLOAD = _svg(
    "M12 3.5a1 1 0 0 1 1 1v8.2l2.3-2.3a1 1 0 0 1 1.4 1.4l-4 4a1 1 0 0 1-1.4 0l-4-4a1 1 0 1 1 1.4-1.4l2.3 2.3V4.5"
    "a1 1 0 0 1 1-1zM6 19a1 1 0 0 1 1-1h10a1 1 0 1 1 0 2H7a1 1 0 0 1-1-1z"
)

DOWNLOAD_CSS = """
/* BRM View — login downloads. The sign-in card stays a sign-in card.
   Below 820px this block sits under it. From 820px the two cards share
   one row so a 1280×720 desktop shows the page without scrolling. */
.rd-auth-bg .brm-dl.card {
    border-top-width: 2px;
    border-top-color: var(--rd-accent);
}
.brm-dl,
.brm-dl-list,
.brm-dl-list > li,
.brm-dl-item {
    min-width: 0;
    max-width: 100%;
}
.brm-dl {
    color: var(--rd-ink);
}
.brm-dl-title {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
    color: var(--rd-ink);
}
.brm-dl-lead {
    margin: 2px 0 14px;
    font-size: 12.5px;
    color: var(--rd-ink-muted);
}
.brm-dl-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    list-style: none;
    margin: 0;
    padding: 0;
}
.brm-dl-item {
    display: flex;
    align-items: center;
    gap: 10px;
    min-height: 44px;
    padding: 8px 12px;
    border: 1px solid var(--rd-border-strong);
    border-radius: var(--rd-radius-sm);
    background: var(--rd-surface-2);
    color: var(--rd-ink);
    text-decoration: none;
    transition: background-color .15s ease, border-color .15s ease;
}
a.brm-dl-item:hover,
a.brm-dl-item:focus-visible {
    background: var(--rd-surface-3);
    border-color: rgba(var(--rd-accent-rgb), 0.45);
    color: var(--rd-ink);
    text-decoration: none;
}
a.brm-dl-item:focus-visible,
.brm-dl-more a:focus-visible {
    outline: 2px solid var(--rd-accent-ink);
    outline-offset: 2px;
}
.brm-dl-icon {
    flex: 0 0 auto;
    width: 22px;
    height: 22px;
    color: var(--rd-accent-ink);
}
.brm-dl-icon svg,
.brm-dl-go svg {
    display: block;
    width: 100%;
    height: 100%;
}
.brm-dl-icon .brm-hole {
    fill: var(--rd-surface-2);
}
a.brm-dl-item:hover .brm-dl-icon .brm-hole,
a.brm-dl-item:focus-visible .brm-dl-icon .brm-hole {
    fill: var(--rd-surface-3);
}
.brm-dl-name {
    flex: 1 1 auto;
    min-width: 0;
    font-size: 14px;
    font-weight: 600;
    line-height: 1.2;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.brm-dl-meta {
    flex: 0 1 auto;
    min-width: 0;
    max-width: 58%;
    font-size: 12px;
    line-height: 1.2;
    color: var(--rd-ink-muted);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.brm-dl-go {
    flex: 0 0 auto;
    width: 16px;
    height: 16px;
    color: var(--rd-ink-dim);
}
a.brm-dl-item:hover .brm-dl-go,
a.brm-dl-item:focus-visible .brm-dl-go {
    color: var(--rd-accent-ink);
}
.brm-dl-soon {
    cursor: default;
}
.brm-dl-soon .brm-dl-icon {
    color: var(--rd-ink-muted);
}
.brm-dl-pill {
    flex: 0 1 auto;
    min-width: 0;
    max-width: 68%;
    padding: 3px 8px;
    border-radius: var(--rd-radius-pill);
    background: rgba(var(--rd-ink-muted-rgb), 0.14);
    color: var(--rd-ink-muted);
    font-size: 11.5px;
    font-weight: 600;
    line-height: 1.3;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.brm-dl-more {
    margin: 12px 0 0;
    text-align: center;
    font-size: 12.5px;
}
.brm-dl-more a {
    color: var(--rd-accent-ink);
    font-weight: 600;
    text-decoration: none;
}
.brm-dl-more a:hover,
.brm-dl-more a:focus-visible {
    text-decoration: underline;
    text-underline-offset: 2px;
}
@media (prefers-reduced-motion: reduce) {
    .brm-dl-item {
        transition: none;
    }
}
@media (min-width: 820px) {
    .rd-auth-page:has(.brm-dl) > .container {
        max-width: 888px;
    }
    .rd-auth-page:has(.brm-dl) > .container > .row {
        margin-left: 0;
        margin-right: 0;
        justify-content: center;
    }
    .rd-auth-page:has(.brm-dl) .col-xxl-4 {
        display: grid;
        grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
        column-gap: 20px;
        align-items: stretch;
        width: 100%;
        max-width: 840px;
        flex: 0 0 auto;
        margin-inline: auto;
        padding-left: 0;
        padding-right: 0;
    }
    .rd-auth-page:has(.brm-dl) .col-xxl-4 > .card:not(.brm-dl) {
        grid-column: 1;
        grid-row: 1;
        margin-bottom: 0;
    }
    .rd-auth-page:has(.brm-dl) .col-xxl-4 > .brm-dl {
        grid-column: 2;
        grid-row: 1;
        margin-bottom: 0;
    }
    .rd-auth-page:has(.brm-dl) .col-xxl-4 > .text-center {
        grid-column: 1 / -1;
        grid-row: 2;
    }
}
"""

# The card close of resources/views/auth/login.blade.php in CortenDesk 1.24.0.
_LOGIN_DOWNLOAD_ANCHOR = (
    "            @endif\n"
    "        </div>\n"
    "    </div>\n"
    "@endsection\n"
)


def _file_title(url):
    base = url.split("?", 1)[0].rstrip("/").rsplit("/", 1)[-1]
    if "." not in base:
        return ""
    return f' title="{html.escape(base, quote=True)}"'


def _href(url):
    return html.escape(url, quote=True)


def _download_link(icon, name, meta, url):
    return (
        "<li>\n"
        f'  <a class="brm-dl-item" href="{_href(url)}"{_file_title(url)}>\n'
        f'    <span class="brm-dl-icon">{icon}</span>\n'
        f'    <span class="brm-dl-name">{html.escape(name)}</span>\n'
        f'    <span class="brm-dl-meta">{html.escape(meta)}</span>\n'
        f'    <span class="brm-dl-go">{ICON_DOWNLOAD}</span>\n'
        "  </a>\n"
        "</li>"
    )


def _download_soon(icon, name, pill):
    return (
        "<li>\n"
        '  <span class="brm-dl-item brm-dl-soon">\n'
        f'    <span class="brm-dl-icon">{icon}</span>\n'
        f'    <span class="brm-dl-name">{html.escape(name)}</span>\n'
        f'    <span class="brm-dl-pill">{html.escape(pill)}</span>\n'
        "  </span>\n"
        "</li>"
    )


def _android_meta(url):
    if "play.google.com" in url:
        return "Play Store"
    return "APK assinado"


def _ios_meta(url):
    if "apps.apple.com" in url:
        return "App Store"
    if "testflight.apple.com" in url:
        return "TestFlight"
    return "Abrir"


def login_downloads_markup():
    urls = _resolved_downloads()
    for key in ("windows", "windows_arm", "mac_arm", "mac_x64", "linux", "android", "all"):
        if not urls[key]:
            die(f"download URL {key} is empty")
    if urls["ios"]:
        ios = _download_link(ICON_IOS, "iOS", _ios_meta(urls["ios"]), urls["ios"])
    else:
        ios = _download_soon(ICON_IOS, "iOS", "Em breve · TestFlight")
    items = "\n".join((
        _download_link(ICON_WINDOWS, "Windows", "x64 · .exe", urls["windows"]),
        _download_link(ICON_WINDOWS, "Windows", "ARM64 · .exe", urls["windows_arm"]),
        _download_link(ICON_APPLE, "macOS", "Apple Silicon · .dmg", urls["mac_arm"]),
        _download_link(ICON_APPLE, "macOS", "Intel · .dmg", urls["mac_x64"]),
        _download_link(ICON_LINUX, "Linux", "x64 · .deb", urls["linux"]),
        _download_link(ICON_ANDROID, "Android", _android_meta(urls["android"]), urls["android"]),
        ios,
    ))
    indented = "\n".join(("      " + line) if line else "" for line in items.split("\n"))
    catalog = html.escape(urls["all"], quote=True)
    markup = (
        '<section class="card brm-dl" aria-labelledby="brm-dl-title">\n'
        '  <div class="card-body">\n'
        '    <p id="brm-dl-title" class="brm-dl-title">Baixar BRM View</p>\n'
        '    <p class="brm-dl-lead">Para o computador ou o celular.</p>\n'
        '    <ul class="brm-dl-list">\n'
        f"{indented}\n"
        "    </ul>\n"
        '    <p class="brm-dl-more"><a href="'
        f'{catalog}" target="_blank" rel="noopener noreferrer">'
        "Todas as versões · MSI, ARM64, RPM e Arch</a></p>\n"
        "  </div>\n"
        "</section>\n"
    )
    if "@" in markup or "{{" in markup or "}}" in markup:
        die("login download markup is not static HTML")
    pad = "    "
    return "".join(pad + line if line else line for line in markup.splitlines(True))


# CortenDesk 1.24.0 paints the signed-out pages with login-bkg.jpg (an
# orange circuit photograph) on body.rd-auth-bg::before. The SVG is an
# overlay; the slate behind it is this rule, so light mode can swap the
# field without a second asset.
_LOGIN_BG_OLD = (
    "body.rd-auth-bg {\n"
    "    background-color: #171d29;\n"
    "}\n"
    "body.rd-auth-bg::before {\n"
    "    content: \"\";\n"
    "    position: fixed;\n"
    "    inset: 0;\n"
    "    z-index: -1;\n"
    "    background: url('../images/login-bkg.jpg') center center / cover no-repeat;\n"
    "}\n"
)

_LOGIN_BG_NEW = (
    "body.rd-auth-bg {\n"
    "    background-color: #070d19;\n"
    "}\n"
    "body.rd-auth-bg::before {\n"
    "    content: \"\";\n"
    "    position: fixed;\n"
    "    inset: 0;\n"
    "    z-index: -1;\n"
    "    background-color: #070d19;\n"
    "    background-image:\n"
    "        url('../images/brm-login-bg.svg'),\n"
    "        radial-gradient(980px 560px at 8% 0%, rgba(37, 99, 235, 0.28), transparent 68%),\n"
    "        radial-gradient(820px 520px at 100% 100%, rgba(16, 185, 129, 0.16), transparent 70%),\n"
    "        radial-gradient(640px 400px at 96% 8%, rgba(6, 182, 212, 0.14), transparent 70%),\n"
    "        linear-gradient(180deg, #070d19 0%, #0b1220 54%, #070d19 100%);\n"
    "    background-position: center center;\n"
    "    background-size: cover;\n"
    "    background-repeat: no-repeat;\n"
    "}\n"
    "html[data-bs-theme=\"light\"] body.rd-auth-bg,\n"
    "html[data-bs-theme=\"light\"] body.rd-auth-bg::before {\n"
    "    background-color: #e7eef6;\n"
    "}\n"
    "html[data-bs-theme=\"light\"] body.rd-auth-bg::before {\n"
    "    background-image:\n"
    "        url('../images/brm-login-bg.svg'),\n"
    "        radial-gradient(980px 560px at 8% 0%, rgba(37, 99, 235, 0.16), transparent 68%),\n"
    "        radial-gradient(820px 520px at 100% 100%, rgba(16, 185, 129, 0.12), transparent 70%),\n"
    "        radial-gradient(640px 400px at 96% 8%, rgba(6, 182, 212, 0.12), transparent 70%),\n"
    "        linear-gradient(180deg, #f3f7fb 0%, #e7eef6 52%, #dbe6f2 100%);\n"
    "}\n"
    "html[data-bs-theme=\"light\"] .rd-auth-note {\n"
    "    color: rgba(22, 32, 44, 0.72);\n"
    "}\n"
    "html[data-bs-theme=\"light\"] .rd-auth-note a:hover,\n"
    "html[data-bs-theme=\"light\"] .rd-auth-note a:focus-visible {\n"
    "    color: #023E83;\n"
    "}\n"
)


def retarget_login_background():
    asset = require_file(APP / "public/assets/images/brm-login-bg.svg")
    svg = asset.read_text(encoding="utf-8")
    if "<svg" not in svg or len(svg) < 800:
        die("brm-login-bg.svg is not a usable background")
    folded = svg.lower()
    for banned in ("#e2652e", "#c9541f", "#f59e0b", "#f97316", "#fbbf24", "orange", "amber"):
        if banned in folded:
            die(f"login background still has {banned}")
    for required in ("#2563eb", "#38bdf8", "#10b981", "#06b6d4", "#070d19", "#0b1220"):
        if required not in folded:
            die(f"login background is missing {required}")
    css_path = APP / "public/assets/css/cortendesk.css"
    replace_exact(css_path, _LOGIN_BG_OLD, _LOGIN_BG_NEW, 1)
    css = read_text(css_path)
    if "login-bkg.jpg" in css:
        die("login background still points at login-bkg.jpg")
    if css.count("brm-login-bg.svg") != 2:
        die("login background was not retargeted for both themes")
    if "#070d19" not in css or "#0b1220" not in css or "#e7eef6" not in css:
        die("login background lost a BRM field colour")


def inject_login_downloads():
    login = APP / "resources/views/auth/login.blade.php"
    guest = APP / "resources/views/layouts/guest.blade.php"
    css_path = APP / "public/assets/css/cortendesk.css"
    markup = login_downloads_markup()
    replacement = (
        "            @endif\n"
        "        </div>\n"
        "    </div>\n"
        + markup
        + "@endsection\n"
    )
    replace_exact(login, _LOGIN_DOWNLOAD_ANCHOR, replacement, 1)

    css_file = require_file(css_path)
    css = css_file.read_text(encoding="utf-8")
    marker = "BRM View — login downloads"
    if marker in css:
        die("cortendesk.css already contains the login download block")
    if not css.endswith("\n"):
        css += "\n"
    css_file.write_text(css + DOWNLOAD_CSS, encoding="utf-8")

    text = read_text(login)
    for required in (
        "@csrf",
        'method="POST"',
        "route('login.attempt')",
        'name="username"',
        'name="password"',
        'type="submit"',
        "route('downloads.index')",
        "Baixar BRM View",
    ):
        if required not in text:
            die(f"login view lost {required!r}")
    if text.find("brm-dl") < text.find("@csrf") or text.rfind("@endsection") < text.find("brm-dl"):
        die("login downloads are not under the sign-in card")
    urls = _resolved_downloads()
    for key in ("windows", "windows_arm", "mac_arm", "mac_x64", "linux", "android", "all"):
        if text.count(f'href="{_href(urls[key])}"') != 1:
            die(f"login view should contain {key} URL once")
    if urls["ios"]:
        if text.count(f'href="{_href(urls["ios"])}"') != 1 or "Em breve · TestFlight" in text:
            die("iOS URL did not replace the TestFlight pill")
    else:
        if "Em breve · TestFlight" not in text or '<a class="brm-dl-item brm-dl-soon"' in text:
            die("iOS row must be the TestFlight pill, not a link")
        if 'class="brm-dl-item brm-dl-soon"' not in text:
            die("iOS pill is missing")
    footer = read_text(guest)
    if "nav.auth_footer" not in footer or "@yield('content')" not in footer:
        die("guest layout lost the auth footer")
    if "brm-dl" in footer:
        die("login downloads leaked into the guest layout")
    if marker not in read_text(css_path):
        die("login download CSS was not written")


def clear_compiled_views():
    views = require_dir(APP / "storage/framework/views")
    for compiled in views.glob("*.php"):
        compiled.unlink()


# Static store pages. nginx try_files serves /app/public before index.php,
# so these never reach the auth middleware. See assert_static_pages_are_public.
PUBLIC_PAGES = (
    "privacidade.html",
    "excluir-conta.html",
    "suporte.html",
    "termos.html",
    "download.html",
)
_PAGE_SIGNATURE = "© 2026 BRM View · Bessa Sistema LTDA · CNPJ 48.214.136/0001-20 · Rodriketu Overcome"
_IOS_SOON_ROW = '        <li id="brm-dl-ios">iOS <span>Em breve · TestFlight</span></li>'
_SUPPORT_DOWNLOADS = "      <!-- brm-downloads -->\n      <!-- /brm-downloads -->\n"

# Guest footer after rename_visible_brand has pointed the note at brmbrasil.com.
# One line, and a step less top margin, so the 1280×720 login stays one screen.
_LOGIN_LEGAL_OLD = (
    '                    <div class="text-center mt-3">\n'
    '                        <p class="rd-auth-note"><a href="https://brmbrasil.com/">{{ __(\'nav.auth_footer\', [\'year\' => now()->year]) }}</a></p>\n'
    '                    </div>\n'
)
_LOGIN_LEGAL_NEW = (
    '                    <div class="text-center mt-2">\n'
    '                        <p class="rd-auth-note brm-legal mb-0"><a href="https://brmbrasil.com/">{{ __(\'nav.auth_footer\', [\'year\' => now()->year]) }}</a>'
    ' · <a href="/privacidade.html">Privacidade</a>'
    ' · <a href="/termos.html">Termos</a>'
    ' · <a href="/suporte.html">Suporte</a>'
    ' · <a href="/download.html">Downloads</a></p>\n'
    '                    </div>\n'
)


def _download_row(name, meta, url):
    return (
        f'        <li><a href="{_href(url)}">{html.escape(name)} '
        f"<span>{html.escape(meta)}</span></a></li>"
    )


def _anchor_hrefs(block):
    found = []
    needle = '<a href="'
    start = 0
    while True:
        at = block.find(needle, start)
        if at < 0:
            return found
        value_at = at + len(needle)
        end = block.find('"', value_at)
        if end < 0:
            die("support download markup has an unclosed href")
        found.append(block[value_at:end])
        start = end + 1


def _support_downloads_markup(urls):
    android_meta = _android_meta(urls["android"])
    rows = [
        _download_row("Windows", "x64 · .exe", urls["windows"]),
        _download_row("Windows", "ARM64 · .exe", urls["windows_arm"]),
        _download_row("macOS", "Apple Silicon · .dmg", urls["mac_arm"]),
        _download_row("macOS", "Intel · .dmg", urls["mac_x64"]),
        _download_row("Linux", "x64 · .deb", urls["linux"]),
        _download_row("Android", android_meta, urls["android"]),
    ]
    expected = [
        urls["windows"],
        urls["windows_arm"],
        urls["mac_arm"],
        urls["mac_x64"],
        urls["linux"],
        urls["android"],
    ]
    if urls["ios"]:
        rows.append(_download_row("iOS", _ios_meta(urls["ios"]), urls["ios"]))
        expected.append(urls["ios"])
    else:
        rows.append(_IOS_SOON_ROW)
    expected.append(urls["all"])
    block = (
        "      <ul class=\"dl\">\n"
        + "\n".join(rows)
        + "\n      </ul>\n"
        + f'      <p class="more"><a href="{_href(urls["all"])}">'
        + "Todas as versões · MSI, ARM64, RPM e Arch</a></p>\n"
    )
    if _anchor_hrefs(block) != [_href(url) for url in expected]:
        die("support download hrefs do not match the resolved URLs")
    if not urls["ios"] and _IOS_SOON_ROW not in block:
        die("support downloads lost the TestFlight note")
    if f"<span>{html.escape(android_meta)}</span>" not in block:
        die("support downloads lost the Android label")
    return block


def publish_public_pages():
    src = require_dir(SRC / "pages")
    public = require_dir(APP / "public")
    for name in PUBLIC_PAGES + ("brm-legal.css",):
        file = require_file(src / name)
        text = file.read_text(encoding="utf-8")
        if name.endswith(".html") and "<!-- Rodriketu Overcome -->" not in text:
            die(f"{name} is missing the copyright signature")
        (public / name).write_text(text, encoding="utf-8")

    suporte_path = public / "suporte.html"
    text = suporte_path.read_text(encoding="utf-8")
    if text.count(_SUPPORT_DOWNLOADS) != 1:
        die("suporte.html is missing the download marker")
    urls = _resolved_downloads()
    block = _support_downloads_markup(urls)
    text = text.replace(_SUPPORT_DOWNLOADS, block, 1)
    suporte_path.write_text(text, encoding="utf-8")

    for name in PUBLIC_PAGES:
        body = (public / name).read_text(encoding="utf-8")
        if 'lang="pt-BR"' not in body:
            die(f"{name} is not pt-BR")
        if _PAGE_SIGNATURE not in body or "contato@digmidia.com" not in body:
            die(f"{name} is missing the footer or the contact email")
        for other in PUBLIC_PAGES:
            if f'href="/{other}"' not in body:
                die(f"{name} does not link to {other}")
    suporte = (public / "suporte.html").read_text(encoding="utf-8")
    start = suporte.find('      <ul class="dl">')
    end = suporte.find("Todas as versões · MSI, ARM64, RPM e Arch</a></p>\n", start)
    if start < 0 or end < 0:
        die("suporte.html lost the download list")
    published = suporte[start:end]
    if _anchor_hrefs(published) != _anchor_hrefs(block):
        die("published support hrefs do not match the resolved URLs")
    if not urls["ios"] and "Em breve · TestFlight" not in published:
        die("suporte.html lost the TestFlight note")


def inject_login_legal_links():
    guest = APP / "resources/views/layouts/guest.blade.php"
    replace_exact(guest, _LOGIN_LEGAL_OLD, _LOGIN_LEGAL_NEW, 1)
    text = read_text(guest)
    for path in ("/privacidade.html", "/termos.html", "/suporte.html", "/download.html"):
        if text.count(f'href="{path}"') != 1:
            die(f"login footer should link {path} once")
    if "nav.auth_footer" not in text or "https://brmbrasil.com/" not in text:
        die("login footer lost the BRM note")
    if "brm-dl" in text:
        die("login downloads leaked into the guest layout")


def assert_static_pages_are_public():
    template = Path(os.environ.get("BRAND_NGINX", "/etc/nginx/nginx.conf.template"))
    text = read_text(template)
    if "root /app/public;" not in text:
        die("nginx root is not /app/public")
    if "try_files $uri $uri/ /index.php?$query_string;" not in text:
        die("nginx does not serve an existing file before PHP")
    try_at = text.find("try_files $uri $uri/ /index.php?$query_string;")
    root_at = text.find("root /app/public;")
    if root_at < 0 or try_at < root_at:
        die("try_files is not the public-file handler for /app/public")
    routes = read_text(APP / "routes/web.php")
    for name in PUBLIC_PAGES:
        if name in routes:
            die(f"routes/web.php mentions {name}; it would not stay a static file")
        page = APP / "public" / name
        if not page.is_file() or page.stat().st_size < 500:
            die(f"{page} was not published")


def main():
    write_logos()
    write_manifest()
    recolor_console_css()
    recolor_webclient_css()
    rename_visible_brand()
    retarget_login_background()
    inject_login_downloads()
    publish_public_pages()
    inject_login_legal_links()
    assert_static_pages_are_public()
    clear_compiled_views()
    print("brand: BRM View applied")


if __name__ == "__main__":
    main()
