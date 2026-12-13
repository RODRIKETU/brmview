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


def clear_compiled_views():
    views = require_dir(APP / "storage/framework/views")
    for compiled in views.glob("*.php"):
        compiled.unlink()


def main():
    write_logos()
    write_manifest()
    recolor_console_css()
    recolor_webclient_css()
    rename_visible_brand()
    clear_compiled_views()
    print("brand: BRM View applied")


if __name__ == "__main__":
    main()
