"""v0.2.1 static/asset verification: minimal app icon set consistency + application name (MusicCover Studio).

Icons (CONTRACT_V2 §6.6 v0.2.1): deep-graphite rounded squircle (solid or very light vertical shading; no glow,
no rings, no stars, no blue arc, no drop shadow) + 5 equal-width rounded vertical bars (center tallest, symmetric,
silver/light grey; ONLY the center bar in Logic blue #4DA3FF). build/icon.svg/png/icns/ico + build/brand-icon.svg +
web/public/brand-icon.svg + web/public/favicon.svg use the same mark (small variants may drop the squircle).

App name: menu bar / Dock / taskbar / About must show "MusicCover Studio" (never "Electron", also in dev):
electron/main.js `app.setName('MusicCover Studio')`, custom macOS app menu first item labeled MusicCover Studio
(with About/Hide/Quit), `app.setAboutPanelOptions` applicationName; package productName/executable consistent.
"""
from __future__ import annotations

import json
import re
import subprocess
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO = TESTS_DIR.parent
BUILD = REPO / "build"
PUBLIC = REPO / "web" / "public"
ACCENT = "#4DA3FF"
SILVER = {"#EDEEF0", "#EDEDED", "#F1F2F4", "#D2D5DA", "#B4B9C1", "#FFFFFF", "#E8E8EA", "#E5E7EB"}


def _read(p: Path) -> str:
    return p.read_text("utf-8", errors="replace")


def _rects(svg: str) -> list[dict]:
    out = []
    for m in re.finditer(r"<rect\b([^>]*)/?>", svg):
        attrs = dict(re.findall(r'([a-zA-Z-]+)="([^"]*)"', m.group(1)))
        if "x" in attrs and "y" in attrs and "width" in attrs and "height" in attrs:
            out.append({k: attrs.get(k) for k in ("x", "y", "width", "height", "rx", "fill")})
    return out


class IconAssetsTest(unittest.TestCase):
    maxDiff = None

    def test_01_icon_svg_minimal_mark(self):
        svg = _read(BUILD / "icon.svg")
        self.assertIn("MusicCover Studio", svg, "icon.svg aria-label should be MusicCover Studio")
        rects = _rects(svg)
        self.assertEqual(len(rects), 5, f"minimal icon must have exactly 5 bars, got {len(rects)}: {rects}")
        # equal width & rounded
        widths = {float(r["width"]) for r in rects}
        self.assertEqual(len(widths), 1, f"bars must have equal width: {widths}")
        w = widths.pop()
        self.assertGreaterEqual(w, 60, f"bar width too thin for 1024 icon: {w}")
        for r in rects:
            self.assertTrue(r.get("rx") and float(r["rx"]) >= w * 0.3, f"bars must be rounded (rx ~ w/2): {r}")
        # x order symmetric, center tallest, heights symmetric
        rects_sorted = sorted(rects, key=lambda r: float(r["x"]))
        xs = [float(r["x"]) for r in rects_sorted]
        centers = [x + float(r["width"]) / 2 for x in xs]
        mid = sum(centers) / len(centers)
        self.assertAlmostEqual(centers[2], mid, delta=1.5, msg=f"center bar not centered: {centers}")
        self.assertAlmostEqual(centers[0] + centers[4], 2 * mid, delta=2.5, msg=f"outer bars not mirrored: {centers}")
        self.assertAlmostEqual(centers[1] + centers[3], 2 * mid, delta=2.5, msg=f"inner bars not mirrored: {centers}")
        hs = [float(r["height"]) for r in rects_sorted]
        self.assertEqual(hs[2], max(hs), f"center bar must be tallest: {hs}")
        self.assertAlmostEqual(hs[0], hs[4], delta=1.0, msg=f"outer bars heights should mirror: {hs}")
        self.assertAlmostEqual(hs[1], hs[3], delta=1.0, msg=f"inner bars heights should mirror: {hs}")
        self.assertGreater(hs[2], hs[1], f"heights must decrease from center outward: {hs}")
        self.assertGreater(hs[1], hs[0], f"heights must decrease from center outward: {hs}")
        # colors: ONLY center bar accent; other 4 silver/light grey
        fills = [str(r.get("fill", "")).upper() for r in rects_sorted]
        self.assertEqual(fills[2], ACCENT, f"center bar must be Logic blue {ACCENT}, got {fills[2]}")
        for i in (0, 1, 3, 4):
            self.assertIn(fills[i], SILVER, f"side bar {i} should be silver/light grey, got {fills[i]}")
        # no rings / stars / blue arc / glow / shadow: only the squircle path + 5 bars
        self.assertNotRegex(svg, r"<circle\b", "no concentric rings/circles allowed in minimal icon")
        self.assertNotRegex(svg, r"<ellipse\b")
        self.assertNotRegex(svg, r"<filter\b|feGaussianBlur|feDropShadow|drop-shadow", "no glow/shadow allowed")
        self.assertNotRegex(svg, r"<polygon\b|<star\b", "no stars allowed")
        paths = re.findall(r"<path\b[^>]*>", svg)
        self.assertEqual(len(paths), 1, f"only the squircle path is allowed, got {len(paths)}")
        self.assertNotIn(ACCENT, paths[0].upper(), "squircle path must not be the blue arc decoration")
        # at most one very-light vertical shading gradient, dark graphite stops only
        grads = re.findall(r"<linearGradient\b([^>]*)>(.*?)</linearGradient>", svg, re.S)
        self.assertLessEqual(len(grads), 1, f"at most one light vertical shading gradient, got {len(grads)}")
        self.assertNotRegex(svg, r"radialGradient", "no radial glow gradient")
        if grads:
            attrs, body = grads[0]
            a = dict(re.findall(r'([a-zA-Z0-9-]+)="([^"]*)"', attrs))
            self.assertEqual(a.get("x1"), a.get("x2"), f"shading gradient must be vertical: {a}")
            stops = re.findall(r'stop-color="(#[0-9A-Fa-f]{6})"', body)
            self.assertTrue(1 <= len(stops) <= 2, f"light shading: {stops}")
            for st in stops:
                rgb = [int(st[i:i + 2], 16) for i in (1, 3, 5)]
                self.assertLess(max(rgb), 80, f"icon background must be deep graphite, got {st}")
                self.assertLess(max(rgb) - min(rgb), 12, f"graphite should be near-neutral, got {st}")
        # squircle: rounded rect path covering ~80% (10% margin), transparent outside
        self.assertRegex(svg, r'viewBox="0 0 1024 1024"')
        self.assertNotRegex(svg, r"<rect[^>]*width=\"1024\"[^>]*height=\"1024\"", "no full-bleed opaque background (transparent outer edge)")

    def test_02_brand_and_favicon_share_the_mark(self):
        icon_svg = _read(BUILD / "icon.svg")
        brand = _read(BUILD / "brand-icon.svg")
        pub_brand = _read(PUBLIC / "brand-icon.svg")
        fav = _read(PUBLIC / "favicon.svg")
        self.assertEqual(brand, pub_brand, "build/brand-icon.svg and web/public/brand-icon.svg must be the same mark")
        for name, svg in (("build/brand-icon.svg", brand), ("web/public/favicon.svg", fav)):
            rects = _rects(svg)
            self.assertEqual(len(rects), 5, f"{name}: minimal mark must have 5 bars, got {len(rects)}")
            rs = sorted(rects, key=lambda r: float(r["x"]))
            fills = [str(r.get("fill", "")).upper() for r in rs]
            self.assertEqual(fills[2], ACCENT, f"{name}: center bar should be {ACCENT}")
            for i in (0, 1, 3, 4):
                self.assertIn(fills[i], SILVER, f"{name}: side bar {i} silver/light grey, got {fills[i]}")
            hs = [float(r["height"]) for r in rs]
            self.assertEqual(hs[2], max(hs), f"{name}: center bar tallest")
            self.assertAlmostEqual(hs[0], hs[4], delta=1.0)
            self.assertAlmostEqual(hs[1], hs[3], delta=1.0)
            self.assertNotRegex(svg, r"<circle\b|<filter\b|feGaussianBlur|feDropShadow|radialGradient", f"{name}: no rings/glow/shadow")
            # same relative silhouette as the app icon (normalize heights by center height)
            i_rects = sorted(_rects(icon_svg), key=lambda r: float(r["x"]))
            i_h = [float(r["height"]) / float(i_rects[2]["height"]) for r in i_rects]
            h = [float(x) / float(hs[2]) for x in hs]
            for a, b in zip(i_h, h):
                self.assertAlmostEqual(a, b, delta=0.06, msg=f"{name}: bar silhouette differs from icon.svg: {h} vs {i_h}")
        # brand/favicon should not contain the blue arc / ring decorations
        for svg in (brand, fav):
            self.assertNotRegex(svg, r"<circle\b", "brand/favicon must be pure bars mark (no ring)")

    def test_03_png_icns_ico_generated_from_new_mark(self):
        for name in ("icon.png", "icon.icns", "icon.ico"):
            p = BUILD / name
            self.assertTrue(p.is_file(), f"missing build/{name}")
            self.assertGreater(p.stat().st_size, 1000, f"build/{name} too small")
        svg_m = (BUILD / "icon.svg").stat().st_mtime
        for name in ("icon.png", "icon.icns", "icon.ico"):
            self.assertGreaterEqual((BUILD / name).stat().st_mtime + 1, svg_m - 120, f"build/{name} looks older than the new icon.svg (not regenerated?)")
        # PNG 1024x1024 + pixel composition: graphite bg, one blue center bar, silver bars, transparent corners
        from PIL import Image

        im = Image.open(BUILD / "icon.png")
        self.assertEqual(im.size, (1024, 1024), f"icon.png must be 1024x1024, got {im.size}")
        rgba = im.convert("RGBA")
        self.assertEqual(rgba.getpixel((2, 2))[3], 0, "outer corners must be transparent (10% margin)")
        px = list(rgba.resize((256, 256)).getdata())
        opaque = [(r, g, b) for r, g, b, a in px if a > 200]
        blue = sum(1 for r, g, b in opaque if b > 190 and b - r > 60 and g > 110)
        silver = sum(1 for r, g, b in opaque if r > 170 and g > 170 and b > 170 and max(r, g, b) - min(r, g, b) < 25)
        dark = sum(1 for r, g, b in opaque if max(r, g, b) < 80)
        tot = max(len(opaque), 1)
        self.assertGreater(blue / tot, 0.015, f"icon.png lacks Logic-blue center bar ({blue}/{tot})")
        self.assertLess(blue / tot, 0.20, f"icon.png has too much blue (should be only the center bar): {blue}/{tot}")
        self.assertGreater(silver / tot, 0.06, f"icon.png lacks silver bars ({silver}/{tot})")
        self.assertGreater(dark / tot, 0.45, f"icon.png lacks graphite background ({dark}/{tot})")
        self.assertLess(blue + silver, dark, "bars should occupy less area than graphite background")
        # 32/64 px recognisability: blue center bar + silver bars survive downscale
        for size in (64, 32):
            small = rgba.resize((size, size))
            spx = [(r, g, b) for r, g, b, a in small.getdata() if a > 128]
            sb = sum(1 for r, g, b in spx if b > 170 and b - r > 45)
            ss = sum(1 for r, g, b in spx if r > 150 and g > 150 and b > 150 and max(r, g, b) - min(r, g, b) < 30)
            self.assertGreater(sb, 0, f"{size}px icon lost the blue center bar")
            self.assertGreater(ss, 0, f"{size}px icon lost the silver bars")
        # icns/ico contain the icon (magic + representations)
        icns = (BUILD / "icon.icns").read_bytes()
        self.assertEqual(icns[:4], b"icns", "icon.icns magic mismatch")
        self.assertIn(b"ic07", icns, "icon.icns should include a 128px+ representation")
        ico = (BUILD / "icon.ico").read_bytes()
        self.assertEqual(ico[:4], b"\x00\x00\x01\x00", "icon.ico magic mismatch")
        self.assertGreaterEqual(int.from_bytes(ico[4:6], "little"), 4, "icon.ico should contain multiple sizes")
        # brand mark used in prod web build
        self.assertTrue((PUBLIC / "brand-icon.svg").is_file())
        self.assertTrue((PUBLIC / "favicon.svg").is_file())
        dist_html = _read(REPO / "web" / "dist" / "index.html") if (REPO / "web" / "dist" / "index.html").is_file() else ""
        self.assertIn("favicon", dist_html.lower(), "dist/index.html should reference the favicon")


class AppNameTest(unittest.TestCase):
    maxDiff = None

    def test_01_main_process_app_name_and_menu(self):
        main = _read(REPO / "electron" / "main.js")
        self.assertIn("app.setName(", main, "main.js must call app.setName('MusicCover Studio')")
        self.assertRegex(main, r"app\.setName\(\s*(APP_NAME|'MusicCover Studio'|\"MusicCover Studio\"|APP_NAME\s*\))", "app.setName should use MusicCover Studio")
        self.assertIn("MusicCover Studio", main)
        self.assertIn("setAboutPanelOptions", main, "About panel must be configured with the app name")
        m = re.search(r"setAboutPanelOptions\s*\(\s*\{([^}]*)\}", main, re.S)
        self.assertIsNotNone(m, "setAboutPanelOptions options block not found")
        self.assertIn("MusicCover Studio", m.group(1), "About panel applicationName must be MusicCover Studio")
        # custom macOS application menu: first top-level label = MusicCover Studio, with About/Hide/Quit
        self.assertRegex(main, r"label:\s*(APP_NAME|'MusicCover Studio'|\"MusicCover Studio\"|`\$\{[^}]*\}`)", "macOS app menu first label must be MusicCover Studio")
        self.assertRegex(main, r"role:\s*'about'", "custom menu should contain About")
        self.assertRegex(main, r"role:\s*'hide'", "custom menu should contain Hide")
        self.assertRegex(main, r"role:\s*'quit'", "custom menu should contain Quit")
        # must not use Electron's default app menu label
        self.assertNotRegex(main, r"label:\s*app\.name\s*[,}]", "menu label should be the explicit MusicCover Studio name (not default Electron)")
        # ensure setName happens before app ready/before window creation
        idx_name = main.find("app.setName(")
        idx_ready = main.find("app.whenReady(")
        self.assertGreater(idx_name, 0)
        if idx_ready > 0:
            self.assertLess(idx_name, idx_ready, "app.setName must run before app.whenReady / window creation")
        # about panel / window title uses the app name
        self.assertRegex(main, r"(title:\s*[^,\n]*MusicCover|setTitle\([^)]*MusicCover|APP_NAME)", "window title should use MusicCover Studio / route titles")

    def test_02_package_metadata_app_name(self):
        pkg = json.loads(_read(REPO / "package.json"))
        self.assertEqual(pkg.get("productName"), "MusicCover Studio")
        build = pkg.get("build", {})
        self.assertEqual(build.get("productName"), "MusicCover Studio")
        self.assertEqual(build.get("appId"), "com.naiteiy.musiccover")
        # version surfaces must agree (v0.2.8: package.json == web/package.json == backend app_version())
        ver = str(pkg.get("version", ""))
        self.assertRegex(ver, r"^0\.2\.\d+$", f"unexpected package version {ver!r}")
        cfg = _read(REPO / "backend" / "config.py")
        m_ver = re.search(r'def app_version\(\) -> str:\s*\n\s*return "([^"]+)"', cfg)
        self.assertIsNotNone(m_ver, "backend app_version() not found in config.py")
        self.assertEqual(ver, m_ver.group(1), "package.json version must match backend app_version()")
        web_ver = json.loads(_read(REPO / "web" / "package.json")).get("version")
        self.assertEqual(web_ver, ver, "web/package.json version must match package.json")
        self.assertEqual(ver, "0.2.8", f"v0.2.8 expected package version, got {ver!r}")
        # favicon/brand used by web UI
        for p in (REPO / "web" / "src" / "components" / "BrandMark.vue", REPO / "web" / "src" / "lib" / "store.ts", REPO / "web" / "src" / "components" / "TopBar.vue"):
            if p.is_file():
                txt = _read(p)
                if "brand-icon" in txt or "BrandMark" in txt:
                    self.assertTrue("brand" in txt.lower() or "BrandMark" in txt, f"{p.name} should use the brand mark")
        # static brand text in shell
        topbar = _read(REPO / "web" / "src" / "components" / "TopBar.vue") if (REPO / "web" / "src" / "components" / "TopBar.vue").is_file() else ""
        if topbar:
            self.assertIn("MusicCover", topbar, "topbar brand should read MusicCover Studio")


if __name__ == "__main__":
    unittest.main(verbosity=2)
