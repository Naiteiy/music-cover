#!/usr/bin/env python3
"""v0.2.6 QA — independent static coverage & consistency checks for the English UI option.

Architecture (docs/I18N.md + lead's v0.2.6 split): `t()` uses **UI_EN** = common+projects+voice+mixer+tools;
`tm()` (backend-originated messages) uses **BACKEND_EN** (backend.ts) first, then UI_EN, then backend regex rules.

This test complements `scripts/check_i18n.py` (which only finds *unwrapped* CJK text):
  A. `scripts/check_i18n.py` full run -> unwrapped CJK must be 0 (allowlist documented).
  B. English dictionaries are loaded **exactly as the app loads them** via Node (TS type stripping), so
     spreads/dynamic rule generation in backend.ts are evaluated for real (`tests/_v026_dump_i18n.mjs`):
       - values non-empty, no CJK (only data literal "临时 · " allowed);
       - `{var}` placeholder parity between Chinese key and English value;
       - duplicate literal keys inside a UI dictionary file; conflicting values for the same key across the
         6 UI dictionaries (merge order common->projects->voice->mixer->tools->update; backend.ts is a separate map);
       - backend rules compile, replacements contain no CJK, `$n` group references valid, no duplicate patterns.
  C. Reverse coverage: every literal Chinese key passed to `t()` exists in UI_EN; literal `tm()` keys are covered
     by BACKEND_EN/UI_EN/rules (anything else is allowlisted with a documented reason); dynamic template-literal
     keys (`${...}`) are listed.
  D. Glossary spot checks for core navigation/actions/terms (docs/I18N.md §5).
  E. Backend message coverage: Chinese string literals from `backend/*.py` tested against BACKEND_EN+UI_EN+rules;
     strict subset = stage / message / raised errors / progress reports (reach the UI via tm()); raw job.log
     lines may stay Chinese (docs/I18N.md §3.6) and are counted separately.

Run:  python tests/test_v026_i18n_static.py
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WEB_SRC = REPO / "web" / "src"
EN_DIR = WEB_SRC / "lib" / "locales" / "en"
UI_FILES = ["common", "projects", "voice", "mixer", "tools", "update"]
DICT_FILES = UI_FILES + ["backend"]
CJK = re.compile(r"[\u4e00-\u9fff]")
PLACEHOLDER = re.compile(r"\{(\w+)\}")
EVIDENCE_DIR = Path(os.environ.get("MUSIC_COVER_QA_ROOT", "/tmp/music-cover-qa/default")) / "evidence"

# Data literals that intentionally stay Chinese inside English copy:
#   "临时 · " is the actual prefix of temporary-project names / folders in the workspace (data name, not UI copy).
ALLOWED_VALUE_CJK = ["临时 · "]

# Literal keys that may legitimately stay Chinese even when passed to tm() (raw-log / unknown fallbacks).
# Keep EMPTY unless a real product limitation is documented in docs/QA_REPORT.md §0.3h / docs/I18N_BACKEND.md.
TM_ALLOW: dict[str, str] = {}
# Unwrapped-CJK allowlist for scripts/check_i18n.py: only the native language name is allowed (checker already allows 简体中文).
CHECK_I18N_ALLOW: list[tuple[str, str]] = []

# Glossary (docs/I18N.md §5) — exact expectations for keys that must exist in UI_EN.
GLOSSARY_EXACT = {
    "首页": "Home", "新建项目": "New project", "设置": "Settings",
    "取消": "Cancel", "保存": "Save", "确认": "Confirm", "删除": "Delete",
    "打开": "Open", "重试": "Retry", "刷新": "Refresh", "返回": "Back",
    "分离": "Separate", "音色": "Voice", "混音": "Mixer", "导出": "Export",
    "响度": "Volume", "主音量": "Master volume", "特效": "FX", "重置": "Reset",
    "静音": "Mute", "独奏": "Solo", "试听": "Preview", "模型库": "Model library",
    "任务": "Jobs", "任务中心": "Job center", "项目": "Projects", "音频": "Audio",
    "运行环境尚未就绪": "Runtime not ready", "多人声分轨": "Multi-vocal split",
}
# key -> accepted English spellings (case-insensitive substring).
GLOSSARY_ONE_OF = {
    "开始分离": ["Start separation", "Start separate"],
    "重新分离": ["Separate again", "Re-separate"],
    "开始转换": ["Start conversion", "Start convert"],
    "重新转换": ["Convert again", "Re-convert"],
    "开始训练": ["Start training", "Train"],
    "导入模型": ["Import model", "Importing models"],
    "一键下载缺失依赖": ["Download missing dependencies", "Download all missing dependencies"],
    "安装 / 修复运行环境": ["Install / Repair runtime", "Install / repair runtime"],
}


# --------------------------------------------------------------------------- JS literal parser (for duplicate-key detection in UI dictionaries)
def _skip_ws_comments(s: str, i: int) -> int:
    n = len(s)
    while i < n:
        c = s[i]
        if c in " \t\r\n":
            i += 1
        elif s.startswith("//", i):
            j = s.find("\n", i)
            i = n if j < 0 else j + 1
        elif s.startswith("/*", i):
            j = s.find("*/", i + 2)
            i = n if j < 0 else j + 2
        else:
            break
    return i


def _read_string(s: str, i: int) -> tuple[str, int]:
    q = s[i]
    assert q in "'\"`", f"not a string at {i}: {s[i:i+20]!r}"
    i += 1
    out: list[str] = []
    n = len(s)
    while i < n:
        c = s[i]
        if c == q:
            return "".join(out), i + 1
        if c == "\\":
            i += 1
            e = s[i]
            simple = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0",
                      "\\": "\\", "'": "'", '"': '"', "`": "`", "/": "/", "$": "$"}
            if e in simple:
                out.append(simple[e]); i += 1
            elif e == "u":
                if i + 1 < n and s[i + 1] == "{":
                    j = s.find("}", i + 2)
                    out.append(chr(int(s[i + 2:j], 16))); i = j + 1
                else:
                    out.append(chr(int(s[i + 1:i + 5], 16))); i += 5
            elif e == "x":
                out.append(chr(int(s[i + 1:i + 3], 16))); i += 3
            elif e == "\n":
                i += 1
            else:
                out.append(e); i += 1
            continue
        out.append(c); i += 1
    raise ValueError("unterminated string")


def _read_value(s: str, i: int) -> tuple[object, int]:
    i = _skip_ws_comments(s, i)
    if s[i] in "'\"`":
        parts = []
        while True:
            v, i = _read_string(s, i)
            parts.append(v)
            j = _skip_ws_comments(s, i)
            if j < len(s) and s[j] == "+":
                i = _skip_ws_comments(s, j + 1)
                if s[i] in "'\"`":
                    continue
            i = j
            break
        return "".join(parts), i
    depth = 0
    j = i
    while j < len(s):
        c = s[j]
        if c in "'\"`":
            _, j = _read_string(s, j); continue
        if c in "[{(":
            depth += 1
        elif c in "]})":
            if depth == 0:
                break
            depth -= 1
        elif c == "," and depth == 0:
            break
        j += 1
    return s[i:j].strip(), j


def scan_ui_dict_dups(path: Path) -> tuple[list[tuple[str, int]], bool]:
    """Return [(key, line)] for duplicate literal keys inside a UI dictionary file + whether a spread was seen."""
    s = path.read_text("utf-8")
    m = re.search(r"export\s+const\s+en\s*(?::[^=]+)?=\s*\{", s)
    if not m:
        return [], False
    i = m.end()
    seen: dict[str, int] = {}
    dups: list[tuple[str, int]] = []
    spread = False
    n = len(s)
    while i < n:
        i = _skip_ws_comments(s, i)
        if i >= n or s[i] == "}":
            break
        if s.startswith("...", i):
            spread = True
            j = s.find(",", i)
            i = n if j < 0 else j + 1
            continue
        if s[i] in "'\"`":
            key, i = _read_string(s, i)
        else:
            mm = re.match(r"[A-Za-z_$][\w$]*", s[i:])
            if not mm:
                break
            key = mm.group(0); i += len(key)
        line = s[:i].count("\n") + 1
        i = _skip_ws_comments(s, i)
        if i >= n or s[i] != ":":
            break
        i = _skip_ws_comments(s, i + 1)
        _, i = _read_value(s, i)
        if key in seen:
            dups.append((key, line))
        seen[key] = line
        i = _skip_ws_comments(s, i)
        if i < n and s[i] == ",":
            i += 1
    return dups, spread


# --------------------------------------------------------------------------- source scanning
def iter_source_files() -> list[Path]:
    files: list[Path] = []
    for p in sorted(WEB_SRC.rglob("*")):
        if not p.is_file() or p.suffix not in (".vue", ".ts", ".js"):
            continue
        posix = str(p).replace("\\", "/")
        if "/locales/en/" in posix or posix.endswith("/lib/i18n.ts") or posix.endswith("/dev-main.ts"):
            continue
        files.append(p)
    return files


def extract_calls() -> dict:
    """Extract literal first arguments of t()/tm() calls across web/src (excluding dictionaries/i18n.ts)."""
    t_keys: dict[str, list[str]] = {}
    tm_keys: dict[str, list[str]] = {}
    dynamic: list[dict] = []
    non_literal: list[dict] = []
    pat = re.compile(r"(?<![\w$.])(t|tm)\(\s*")
    for p in iter_source_files():
        s = p.read_text("utf-8")
        rel = str(p.relative_to(REPO))
        for m in pat.finditer(s):
            fn = m.group(1)
            i = m.end()
            line = s[:i].count("\n") + 1
            if i >= len(s):
                continue
            c = s[i]
            if c in "'\"`":
                try:
                    raw, _ = _read_string(s, i)
                except Exception:
                    continue
                if "${" in raw:
                    if CJK.search(raw):
                        dynamic.append({"file": rel, "line": line, "fn": fn, "raw": raw[:140]})
                    continue
                if not CJK.search(raw):
                    continue
                target = t_keys if fn == "t" else tm_keys
                target.setdefault(raw, []).append(f"{rel}:{line}")
            else:
                mm = re.match(r"[A-Za-z_$][\w$.]*", s[i:])
                if mm:
                    non_literal.append({"file": rel, "line": line, "fn": fn, "expr": mm.group(0)})
    return {"t": t_keys, "tm": tm_keys, "dynamic": dynamic, "non_literal": non_literal}


def extract_backend_strings() -> list[dict]:
    """Extract Chinese string literals from backend/*.py and classify:
       strict = raised errors / stage / message / progress reports (reach UI via tm(): progress, toast, error),
       log    = raw job.log/print lines (allowed to stay Chinese per docs/I18N.md §3.6; counted, not required),
       other  = everything else (labels, warnings, rare messages; informational)."""
    out: list[dict] = []
    seen: dict[str, dict] = {}
    for p in sorted((REPO / "backend").glob("*.py")):
        s = p.read_text("utf-8")
        in_doc = False
        for ln, line in enumerate(s.splitlines(), 1):
            stripped = line.strip()
            tq = stripped.count('"""') + stripped.count("'''")
            if in_doc:
                if tq:
                    in_doc = False
                continue
            if stripped.startswith(('"""', "'''")):
                if tq == 1:
                    in_doc = True
                continue
            if stripped.startswith("#"):
                continue
            is_log = bool(re.search(r"(job\.log|\bprint\(|\b_log\(|\blogs?\.append\(|\bwarn\()", line))
            is_strict = bool(re.search(r"(\braise\b|RuntimeError\(|ValueError\(|TypeError\(|stage\s*=|message\s*=|job\.error\s*=|job\.message\s*=|report\()", line))
            if is_log and not is_strict:
                kind = "log"
            elif is_strict:
                kind = "strict"
            else:
                kind = "other"
            for m in re.finditer(r"(?<![\w])([frbuFRBU]*)(['\"])((?:\\.|(?!\2).)*?)\2", line):
                raw = m.group(3)
                if not CJK.search(raw):
                    continue
                text = raw.replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"').replace("\\'", "'")
                if text in seen:
                    seen[text]["count"] += 1
                    if kind == "strict":
                        seen[text]["kind"] = "strict"
                    continue
                rec = {"text": text, "file": str(p.relative_to(REPO)), "line": ln, "kind": kind, "count": 1}
                seen[text] = rec
                out.append(rec)
    return out


def norm_backend_sample(text: str) -> str:
    """Normalise f-string placeholders for rule matching: {expr} / {expr:.2f} -> '1'."""
    return re.sub(r"\{[^{}]*\}", "1", text)


def js_flags_to_py(flags: str) -> int:
    pyflags = 0
    for f in flags:
        if f == "i":
            pyflags |= re.I
        elif f == "m":
            pyflags |= re.M
        elif f == "s":
            pyflags |= re.S
    return pyflags


def js_repl_to_py(rep: str) -> str:
    return re.sub(r"\$(\d+)", r"\\\1", rep.replace("$$", "\0")).replace("\0", "$")


def run_check_i18n() -> tuple[int, str]:
    py = sys.executable or "python3"
    p = subprocess.run([py, str(REPO / "scripts" / "check_i18n.py")], cwd=str(REPO), capture_output=True, text=True, timeout=180)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def load_i18n_dump() -> dict:
    """Evaluate the locale modules via Node so backend.ts spreads / generated rules are resolved for real."""
    node = os.environ.get("NODE_BIN") or "node"
    p = subprocess.run([node, str(REPO / "tests" / "_v026_dump_i18n.mjs")], cwd=str(REPO), capture_output=True, text=True, timeout=120)
    if p.returncode != 0 or not p.stdout.strip():
        raise RuntimeError(f"node dump failed rc={p.returncode}: {(p.stderr or p.stdout)[-400:]}")
    return json.loads(p.stdout)


class I18nStaticTest(unittest.TestCase):
    maxDiff = None
    dump: dict = {}
    ui_maps: dict[str, dict[str, str]] = {}
    ui_merged: dict[str, str] = {}
    ui_sources: dict[str, str] = {}
    backend_map: dict[str, str] = {}
    backend_rules: list[tuple[re.Pattern, str, dict]] = []
    rule_errors: list[str] = []
    conflicts: list[dict] = []
    dup_keys: list[dict] = []
    spread_files: list[str] = []

    @classmethod
    def setUpClass(cls) -> None:
        cls.dump = load_i18n_dump()
        cls.ui_maps = {}
        cls.backend_map = {}
        cls.backend_rules = []
        cls.rule_errors = []
        cls.conflicts = []
        cls.dup_keys = []
        cls.spread_files = []
        for fn in DICT_FILES:
            info = cls.dump["files"].get(fn) or {}
            if info.get("error"):
                raise RuntimeError(f"cannot load {fn}.ts: {info['error']}")
            if fn == "backend":
                cls.backend_map = dict(info.get("en") or {})
                for i, r in enumerate(info.get("rules") or []):
                    try:
                        rex = re.compile(r["source"], js_flags_to_py(r.get("flags", "")))
                        cls.backend_rules.append((rex, js_repl_to_py(r.get("repl", "")), r))
                    except Exception as exc:  # noqa: BLE001
                        cls.rule_errors.append(f"rule#{i} {r.get('source', '')[:80]!r}: {exc}")
            else:
                cls.ui_maps[fn] = dict(info.get("en") or {})
                dups, spread = scan_ui_dict_dups(EN_DIR / f"{fn}.ts")
                if spread:
                    cls.spread_files.append(fn)
                for key, line in dups:
                    cls.dup_keys.append({"file": fn, "line": line, "key": key})
        cls.ui_merged = {}
        cls.ui_sources = {}
        for fn in UI_FILES:
            for key, val in cls.ui_maps[fn].items():
                if key in cls.ui_merged and cls.ui_merged[key] != val:
                    cls.conflicts.append({"key": key, "file": fn, "prev_source": cls.ui_sources[key],
                                          "prev": cls.ui_merged[key], "new": val})
                cls.ui_merged[key] = val
                cls.ui_sources.setdefault(key, fn)

    def _strip_allowed(self, val: str) -> str:
        for tok in ALLOWED_VALUE_CJK:
            val = val.replace(tok, "")
        return val

    # ---------------------------------------------------------------- A. scripts/check_i18n.py
    def test_01_checker_full_run(self):
        rc, out = run_check_i18n()
        lines = [l for l in out.splitlines() if l.startswith("  ") or l.startswith("== ")]
        m = re.search(r"TOTAL unwrapped CJK lines: (\d+)", out)
        total = int(m.group(1)) if m else -1
        allow_hits, unexpected = [], []
        for l in lines:
            if any(key in l for key, _reason in CHECK_I18N_ALLOW):
                allow_hits.append(l)
            else:
                unexpected.append(l)
        self.assertEqual(total, 0, f"check_i18n: {total} unwrapped CJK lines (unexpected={unexpected[:30]})")
        self.assertEqual(unexpected, [], "unwrapped CJK in UI sources:\n" + "\n".join(unexpected[:40]))
        self.assertEqual(rc, 0, f"check_i18n.py exit code {rc}")

    # ---------------------------------------------------------------- B. dictionary quality
    def test_02_dict_values_nonempty_no_cjk(self):
        bad_empty, bad_cjk = [], []
        for fn in DICT_FILES:
            m = self.backend_map if fn == "backend" else self.ui_maps[fn]
            for key, val in m.items():
                if not isinstance(val, str) or not val.strip():
                    bad_empty.append(f"{fn}: {key!r}")
                elif CJK.search(self._strip_allowed(val)):
                    bad_cjk.append(f"{fn}: {key!r} -> {str(val)[:70]!r}")
        self.assertEqual(bad_empty, [], f"empty EN values: {bad_empty[:20]}")
        self.assertEqual(bad_cjk, [], f"EN values containing CJK: {bad_cjk[:20]}")
        total = len(self.ui_merged) + len(self.backend_map)
        self.assertGreater(total, 1000, f"EN dictionaries unexpectedly small ({total} entries)")

    def test_03_placeholders_parity(self):
        bad = []
        for fn in DICT_FILES:
            m = self.backend_map if fn == "backend" else self.ui_maps[fn]
            for key, val in m.items():
                kp = sorted(set(PLACEHOLDER.findall(key)))
                vp = sorted(set(PLACEHOLDER.findall(str(val))))
                if kp != vp:
                    bad.append(f"{fn}: {key!r}: key={kp} value={vp}")
        self.assertEqual(bad, [], "placeholder mismatch between zh key and EN value:\n" + "\n".join(bad[:30]))

    def test_04_duplicates_and_conflicts(self):
        # duplicate literal keys within a UI dictionary file
        self.assertEqual(self.dup_keys, [], f"duplicate keys inside one UI dict file: {self.dup_keys[:20]}")
        # conflicting EN values for the same key across the 6 UI dictionaries (merge order: common->projects->voice->mixer->tools->update)
        self.assertEqual(self.conflicts, [], "conflicting EN values for the same Chinese key across UI dictionaries (backend.ts is a separate map and is excluded):\n"
                         + "\n".join(json.dumps(c, ensure_ascii=False)[:200] for c in self.conflicts[:20]))
        # backend.ts internal: no duplicate rule patterns
        seen: dict[str, int] = {}
        dup_rules = []
        for _rex, _rep, raw in self.backend_rules:
            k = f"/{raw['source']}/{raw.get('flags', '')}"
            if k in seen:
                dup_rules.append(k)
            seen[k] = 1
        self.assertEqual(dup_rules, [], f"duplicate backend rule patterns: {dup_rules[:10]}")

    def test_05_backend_rules_valid(self):
        self.assertEqual(self.rule_errors, [], f"backend rule regex errors: {self.rule_errors[:10]}")
        self.assertGreaterEqual(len(self.backend_rules), 50, f"backend.ts rules unexpectedly few: {len(self.backend_rules)}")
        bad_cjk, bad_group, bad_null = [], [], []
        for i, (rex, rep, raw) in enumerate(self.backend_rules):
            if CJK.search(rep):
                bad_cjk.append(f"rule#{i}: {rex.pattern[:60]} -> {rep[:60]}")
            ng = len(re.findall(r"(?<!\\)\\[1-9]", rep))
            if ng and rex.groups < 1:
                bad_group.append(f"rule#{i}: replacement uses group but regex has none: {rex.pattern[:70]}")
            if re.search(r"(?<!\\)\\[1-9]", rep):
                # every referenced group index must exist
                for g in re.findall(r"(?<!\\)\\(\d+)", rep):
                    if int(g) > rex.groups:
                        bad_group.append(f"rule#{i}: replacement references ${g} but regex has {rex.groups} groups")
            if re.fullmatch(r"\s*\$1\s*", rep) and rex.groups == 0:
                bad_null.append(i)
        self.assertEqual(bad_cjk, [], f"rule replacements with CJK: {bad_cjk[:10]}")
        self.assertEqual(bad_group, [], f"invalid rule group references: {bad_group[:10]}")
        # rules must actually translate sampled backend strings end-to-end (same chain as tm(): dict -> UI -> rules loop)
        samples = ["准备音频", "导入音频"]
        strict = [r for r in extract_backend_strings() if r["kind"] == "strict"]
        extra = []
        for r in strict:
            if r["text"] in samples:
                continue
            out, how = self._tm_translate(r["text"])
            if how in ("backend", "rule") and not CJK.search(self._strip_allowed(out)):
                extra.append(r["text"])
            if len(extra) >= 3:
                break
        out = []
        for s in samples + extra:
            translated, how = self._tm_translate(s)
            out.append((s, translated, how))
        ok = [t for _s, t, _h in out if t and not CJK.search(self._strip_allowed(t))]
        self.assertGreaterEqual(len(ok), 4, f"sample backend messages not translated by dict/rules: {out}")

    # ---------------------------------------------------------------- C. reverse coverage
    def test_06_t_literal_keys_present(self):
        calls = extract_calls()
        missing = {k: v for k, v in calls["t"].items() if k not in self.ui_merged}
        self.assertEqual(missing, {}, "t() Chinese keys missing from UI_EN (common/projects/voice/mixer/tools/update):\n"
                         + "\n".join(f"  {k!r} used at {v[:3]}" for k, v in list(missing.items())[:40]))

    def _tm_translate(self, raw: str) -> tuple[str, str]:
        """Simulate tm(raw) for English: BACKEND_EN -> UI_EN -> rules (in order, until no CJK)."""
        if raw in self.backend_map:
            return self.backend_map[raw], "backend"
        if raw in self.ui_merged:
            return self.ui_merged[raw], "ui"
        out = raw
        for rex, rep, _raw in self.backend_rules:
            if rex.search(out):
                out = rex.sub(rep, out)
                if not CJK.search(out):
                    break
        return out, ("rule" if out != raw else "")

    def _tm_lookup(self, key: str) -> tuple[bool, str]:
        out, how = self._tm_translate(key)
        if not how:
            return False, ""
        return (not bool(CJK.search(self._strip_allowed(out)))), how

    def test_07_tm_literal_keys_covered(self):
        calls = extract_calls()
        missing = {}
        for k, v in calls["tm"].items():
            if k in TM_ALLOW:
                continue
            ok, _how = self._tm_lookup(k)
            if not ok:
                missing[k] = v
        self.assertEqual(missing, {}, "literal tm() Chinese keys not covered by BACKEND_EN/UI_EN/rules (add to dict or document in TM_ALLOW):\n"
                         + "\n".join(f"  {k!r} used at {v[:3]}" for k, v in list(missing.items())[:40]))

    def test_08_dynamic_template_keys_reviewed(self):
        calls = extract_calls()
        bad = [d for d in calls["dynamic"] if len(re.findall(r"[\u4e00-\u9fff]", d["raw"])) > 6]
        self.assertEqual(bad, [], "dynamic t(`...${...}...`) keys with long Chinese fragments (use t('...{n}...', {n}) instead):\n"
                         + "\n".join(json.dumps(d, ensure_ascii=False) for d in bad[:20]))

    # ---------------------------------------------------------------- D. glossary
    def test_09_glossary_core_terms(self):
        bad = []
        for key, want in GLOSSARY_EXACT.items():
            got = self.ui_merged.get(key)
            if got != want:
                bad.append(f"{key!r}: expected {want!r}, got {got!r}")
        for key, alts in GLOSSARY_ONE_OF.items():
            got = self.ui_merged.get(key)
            if got is None:
                bad.append(f"{key!r}: missing from UI_EN")
                continue
            if not any(a.lower() in got.lower() for a in alts):
                bad.append(f"{key!r}: expected one of {alts}, got {got!r}")
        self.assertEqual(bad, [], "glossary mismatches (docs/I18N.md §5):\n" + "\n".join(bad[:30]))

    # ---------------------------------------------------------------- E. backend messages
    def test_10_backend_messages_coverage(self):
        strings = extract_backend_strings()
        covered, uncovered = [], []
        for rec in strings:
            ok, how = self._tm_lookup(rec["text"])
            rec["covered_by"] = how
            (covered if ok else uncovered).append(rec)
        strict = [r for r in strings if r["kind"] == "strict"]
        strict_cov = [r for r in strict if r.get("covered_by")]
        logs = [r for r in strings if r["kind"] == "log"]
        log_cov = [r for r in logs if r.get("covered_by")]
        rate = len(covered) / max(1, len(strings))
        strict_rate = len(strict_cov) / max(1, len(strict))
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        report = {
            "backend_strings_total": len(strings), "covered": len(covered), "uncovered": len(uncovered), "coverage": round(rate, 4),
            "strict_total": len(strict), "strict_covered": len(strict_cov), "strict_coverage": round(strict_rate, 4),
            "log_total": len(logs), "log_covered": len(log_cov), "log_coverage": round(len(log_cov) / max(1, len(logs)), 4),
            "strict_uncovered": [{"file": r["file"], "line": r["line"], "text": r["text"][:120]} for r in strict if not r.get("covered_by")][:100],
            "uncovered_samples": [{"file": r["file"], "line": r["line"], "kind": r["kind"], "text": r["text"][:110]} for r in uncovered[:80]],
            "dict_entries": {fn: len(self.backend_map if fn == "backend" else self.ui_maps[fn]) for fn in DICT_FILES},
            "backend_rules": len(self.backend_rules),
            "ui_rules": 0,
        }
        (EVIDENCE_DIR / "v026_i18n_static_backend.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf-8")
        print(f"\n[i18n] dicts={report['dict_entries']}; backend rules={len(self.backend_rules)}; "
              f"backend strings {len(covered)}/{len(strings)} ({rate:.1%}); strict(stage/error/report) {len(strict_cov)}/{len(strict)} ({strict_rate:.1%}); raw logs {len(log_cov)}/{len(logs)}")
        # Strict subset = strings that reach the UI through tm(): stage / message / raised errors / progress reports.
        # Raw job.log lines may stay Chinese (docs/I18N.md §3.6); they are counted above, not required here.
        self.assertGreaterEqual(strict_rate, 0.75, f"strict (stage/error/report) backend message coverage too low ({strict_rate:.1%}); uncovered: "
                                 + json.dumps([r["text"][:80] for r in strict if not r.get("covered_by")][:20], ensure_ascii=False))

    # ---------------------------------------------------------------- F. architecture & inventory
    def test_11_ui_backend_maps_split(self):
        """t() must read UI_EN (6 UI dicts incl. update) and tm() must read BACKEND_EN first (then UI, then rules)."""
        s = (WEB_SRC / "lib" / "i18n.ts").read_text("utf-8")
        mu = re.search(r"const\s+UI_EN[^=]*=\s*\{([^}]*)\}", s)
        mb = re.search(r"const\s+BACKEND_EN[^=]*=\s*\{([^}]*)\}", s)
        self.assertIsNotNone(mu, "i18n.ts: UI_EN map not found")
        self.assertIsNotNone(mb, "i18n.ts: BACKEND_EN map not found")
        ui_block, be_block = mu.group(1), mb.group(1)
        for f in ("enCommon", "enProjects", "enVoice", "enMixer", "enTools"):
            self.assertIn(f, ui_block, f"UI_EN must include {f}")
        self.assertNotIn("enBackend", ui_block, "i18n.ts: backend dictionary must NOT be merged into UI_EN")
        self.assertIn("enBackend", be_block, "BACKEND_EN must include backend.ts")
        self.assertNotIn("enCommon", be_block, "BACKEND_EN should contain only backend.ts (UI is a fallback in tm)")
        # t() uses UI_EN (not EN)
        mt = re.search(r"export\s+function\s+t\s*\([^)]*\)[^{]*\{(.*?)\n\}", s, re.S)
        self.assertIsNotNone(mt, "t() body not found")
        self.assertIn("UI_EN", mt.group(1), "t() must use UI_EN")
        self.assertNotIn("BACKEND_EN", mt.group(1), "t() must not use BACKEND_EN")
        mm = re.search(r"export\s+function\s+tm\s*\([^)]*\)[^{]*\{(.*?)\n\}", s, re.S)
        self.assertIsNotNone(mm, "tm() body not found")
        self.assertIn("BACKEND_EN", mm.group(1), "tm() must check BACKEND_EN first")
        self.assertIn("UI_EN", mm.group(1), "tm() should fall back to UI_EN")

    def test_12_inventory_and_unused_info(self):
        calls = extract_calls()
        t_keys, tm_keys = set(calls["t"]), set(calls["tm"])
        unused_ui = sorted(k for k in self.ui_merged if k not in t_keys and k not in tm_keys)
        # keys translated but never used as a literal t()/tm() key (may be used through dynamic expressions / arrays)
        info = {
            "ui_merged_keys": len(self.ui_merged), "backend_keys": len(self.backend_map), "backend_rules": len(self.backend_rules),
            "t_literal_unique": len(t_keys), "tm_literal_unique": len(tm_keys),
            "non_literal_calls": len(calls["non_literal"]), "dynamic_template_calls": len(calls["dynamic"]),
            "unused_ui_keys_count": len(unused_ui), "unused_ui_keys_sample": unused_ui[:40],
            "unused_backend_keys_count": len([k for k in self.backend_map if k not in t_keys and k not in tm_keys]),
            "non_literal_sample": calls["non_literal"][:12],
            "handoff": "tm() literal keys not in TM_ALLOW must be in BACKEND_EN/UI_EN or match a backend rule.",
        }
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        (EVIDENCE_DIR / "v026_i18n_inventory.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), "utf-8")
        print(f"\n[i18n] inventory: UI={info['ui_merged_keys']} backend={info['backend_keys']} rules={info['backend_rules']} "
              f"t_lit={info['t_literal_unique']} tm_lit={info['tm_literal_unique']} unused_ui={info['unused_ui_keys_count']} "
              f"non_literal={info['non_literal_calls']} dynamic={info['dynamic_template_calls']}")
        self.assertGreater(info["t_literal_unique"], 800, "unexpectedly few t() literal keys")


if __name__ == "__main__":
    unittest.main(verbosity=2)
