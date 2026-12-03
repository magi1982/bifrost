"""GUI self-check against the demo server: overflow, horizontal scroll, JS errors, clickable buttons.

python tools/gui_check.py [base_url] [out_dir]
"""

import json
import os
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8780/"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="bifrost-gui-"))
OUT.mkdir(parents=True, exist_ok=True)
# every area/sub-tab of the navigation (index.html NAV, 0.38)
TABS = [
    "home/now",
    "home/happening",
    "map/live",
    "map/config",
    "people/people",
    "people/moves",
    "loc/rx",
    "loc/signal",
    "loc/near",
    "recog/everyday",
    "recog/routines",
    "safety/incidents",
    "safety/questions",
    "safety/alarm",
    "setup/sens",
    "setup/msg",
    "setup/house",
    "setup/tips",
    "setup/bak",
    "xp/balance",
    "xp/learn",
    "xp/detect",
    "xp/locfine",
    "xp/raw",
]
CLICK_TABS = ("recog/routines", "recog/everyday", "people/people", "safety/incidents", "home/now", "home/happening", "loc/rx")
GO = "v => go(v)"
WHERE = "() => S.area + '/' + S.sub"

OVERFLOW_JS = """() => {
  const bad = [];
  for (const el of document.querySelectorAll('main *')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || el.closest('svg')) continue;
    if (cs.textOverflow === 'ellipsis' && el.scrollWidth > el.clientWidth + 2 && el.clientWidth < 120) {
      bad.push('squeezed ' + (el.className || el.tagName) + ': ' + (el.textContent || '').trim().slice(0, 40)); continue; }
    if (cs.overflowX === 'auto' || cs.overflowX === 'scroll' || cs.textOverflow === 'ellipsis') continue;
    if (el.scrollWidth > el.clientWidth + 2 && el.clientWidth > 0 && !['INPUT','SELECT','TEXTAREA'].includes(el.tagName)) {
      const p = el.parentElement && getComputedStyle(el.parentElement);
      if (p && (p.overflowX === 'auto' || p.textOverflow === 'ellipsis')) continue;
      bad.push((el.className || el.tagName) + ': ' + (el.textContent || '').trim().slice(0, 40));
    }
  }
  for (const g of document.querySelectorAll('main .grow')) if (g.clientWidth > 0 && g.clientWidth < 140) bad.push('narrow column: ' + (g.textContent || '').trim().slice(0, 30));
  return {bad: bad.slice(0, 12), page: document.documentElement.scrollWidth - window.innerWidth};
}"""


# 0.34: map symbols must look the same size on every screen (about 24 px) – measure each disc and label group
ICON_JS = """() => {
  let big = 0, n = 0;
  for (const g of document.querySelectorAll('svg.hmsvg .hmic')) {
    /* 0.44: measure the head of the icon design, not the halo, pulse or rings around it */
    const c = g.querySelector('.icchip, .icbody, .icdrop, .icclay, .iccube') || g.querySelector('circle');
    if (!c) continue;
    const r = c.getBoundingClientRect();
    if (!r.width) continue;
    n++; big = Math.max(big, r.width);
  }
  /* 0.35.1: resize handles and strip points keep their screen size too */
  for (const h of document.querySelectorAll('svg.hmsvg .hmhandle, svg.hmsvg .hmsp, svg.hmsvg .hmmh')) {
    const r = h.getBoundingClientRect();
    if (!r.width) continue;
    n++; big = Math.max(big, r.width);
  }
  return {n, big: Math.round(big * 10) / 10};
}"""
ICON_MAX = 32
MAP_TABS = ("house/live", "house/config")

ENGLISH_JS = r"""() => {
  const words = 'the|is|are|and|with|not|of|for|from|only|never|when|while|Home|Away|Asleep|Leaving|Arriving|Used|Saved'
    + '|Search|Last|Activity|entries|Entities|Learning|Patterns|Shadow|Guest|confidence|Why';
  const rx = new RegExp('\\b(' + words + ')\\b');
  const out = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    const p = n.parentElement;
    if (!p || p.closest('script,style,.tech,.eid,code') || getComputedStyle(p).display === 'none') continue;
    const t = n.nodeValue.trim().replace(/Home[- ]Assistant/g, '');
    if (t.length < 3 || /^[a-z_]+\.[a-z0-9_]+/.test(t)) continue;
    if (rx.test(t)) out.push(t.slice(0, 80));
  }
  return out;
}"""


def run() -> int:
    problems = []
    with sync_playwright() as p:
        chrome = os.environ.get("BIFROST_CHROME") or ("/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None)
        b = p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
        # 0.34: symbol size on the maps (live, editor, full screen) at many widths, also after a resize
        for scheme, w, h in (("light", 390, 844), ("dark", 1280, 900), ("light", 1920, 1080), ("dark", 2560, 1440)):
            ctx = b.new_context(viewport={"width": w, "height": h}, color_scheme=scheme, locale="de-CH")
            pg = ctx.new_page()
            pg.goto(BASE)
            pg.wait_for_timeout(800)
            for view in ("live", "editor", "fullscreen", "resized"):
                pg.evaluate(GO, "house/config" if view == "editor" else "house/live")
                pg.wait_for_timeout(700)
                if view == "editor":
                    pg.evaluate("() => { const b = document.querySelector('[data-hmedit]'); if (b) b.click(); }")
                    pg.wait_for_timeout(700)
                if view == "fullscreen":
                    pg.evaluate("() => { const b = document.querySelector('[data-hmopt=full]'); if (b) b.click(); }")
                    pg.wait_for_timeout(700)
                if view == "resized":
                    pg.set_viewport_size({"width": max(390, w // 2), "height": h})
                    pg.wait_for_timeout(400)
                res = pg.evaluate(ICON_JS)
                if res["n"] and res["big"] > ICON_MAX:
                    problems.append({"where": f"icons-{view}-{scheme}-{w}", **res})
                pg.screenshot(path=str(OUT / f"icons-{view}-{scheme}-{w}.png"))
                if view == "resized":
                    pg.set_viewport_size({"width": w, "height": h})
            ctx.close()
        for scheme, w, h in (("light", 1200, 900), ("dark", 1200, 900), ("light", 390, 844), ("dark", 390, 844)):
            ctx = b.new_context(viewport={"width": w, "height": h}, color_scheme=scheme, locale="de-CH")
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
            pg.on("dialog", lambda d: d.dismiss())
            pg.goto(BASE)
            pg.wait_for_timeout(800)
            for tab in TABS:
                pg.evaluate(GO, tab)
                pg.wait_for_timeout(500)
                res = pg.evaluate(OVERFLOW_JS)
                marked = pg.evaluate("() => [document.querySelector('#tabs .active')?.dataset.area, document.querySelector('#subtabs .on')?.dataset.sub].join('/')")
                if marked != tab:
                    problems.append({"where": f"nav-{tab}-{scheme}-{w}", "marked": marked})
                tag = f"{tab.replace('/', '_')}-{scheme}-{w}"
                if res["bad"] or res["page"] > 2:
                    problems.append({"where": tag, **res})
                pg.screenshot(path=str(OUT / f"{tag}.png"), full_page=True)
            # buttons: click every visible, non-destructive button on the interactive tabs
            for tab in CLICK_TABS:
                pg.evaluate(GO, tab)
                pg.wait_for_timeout(400)
                n = pg.evaluate("() => document.querySelectorAll('main button:not([disabled]):not([data-pdel]):not([data-exdel]):not([data-ans]):not([data-wrong])').length")
                for i in range(min(n, 25)):
                    btns = pg.query_selector_all("main button:not([disabled]):not([data-pdel]):not([data-exdel]):not([data-ans]):not([data-wrong])")
                    if i >= len(btns) or not btns[i].is_visible():
                        continue
                    try:
                        btns[i].click(timeout=1500)
                        pg.wait_for_timeout(150)
                    except Exception as e:  # noqa: BLE001
                        if "not attached" not in str(e):
                            problems.append({"where": f"click {tab}#{i}-{scheme}-{w}", "error": str(e)[:120]})
                            continue
                        # the page re-rendered after an async action (e.g. "Learn now") – try the fresh button once
                        pg.wait_for_timeout(1200)
                        fresh = pg.query_selector_all("main button:not([disabled]):not([data-pdel]):not([data-exdel]):not([data-ans]):not([data-wrong])")
                        try:
                            if i < len(fresh) and fresh[i].is_visible():
                                fresh[i].click(timeout=1500)
                        except Exception as e2:  # noqa: BLE001
                            problems.append({"where": f"click {tab}#{i}-{scheme}-{w}", "error": str(e2)[:120]})
                    if pg.evaluate(WHERE) != tab:
                        pg.evaluate(GO, tab)
                        pg.wait_for_timeout(300)
            if scheme == "light" and w > 600:
                leftovers = []
                for tab in TABS:
                    pg.evaluate(GO, tab)
                    pg.wait_for_timeout(500)
                    leftovers += [f"{tab}: {x}" for x in pg.evaluate(ENGLISH_JS)]
                if leftovers:
                    problems.append({"where": "english-in-german", "texts": sorted(set(leftovers))[:60]})
            if errs:
                problems.append({"where": f"js-{scheme}-{w}", "errors": errs[:5]})
            ctx.close()
        b.close()
    print(json.dumps(problems, indent=1, ensure_ascii=False))
    return len(problems)


if __name__ == "__main__":
    sys.exit(1 if run() else 0)
