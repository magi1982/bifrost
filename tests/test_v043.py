"""0.43: the map editor in the order of the work – 5 steps as tabs, the tools of each step, "View" on the right."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
STEPS = ["floors", "rooms", "openings", "devices", "furnish"]


def _steps() -> str:
    a = HTML.index("var PE_STEPS=[")
    return HTML[a : HTML.index("]]];", a) + 4]


def test_five_steps_in_the_order_of_the_work():
    assert re.findall(r'\[\s*"(\w+)","\w+",\[\["select"', _steps()) == STEPS


def test_every_step_has_german_and_english_texts():
    for k in STEPS:
        for key in (f"pe_s_{k}:", f"pe_sh_{k}:"):
            assert HTML.count(key) == 2, key  # DE and EN
    for key in ("pe_steps:", "pe_next:", "pe_view:", "pe_v_see:", "pe_v_colors:", "pe_t_lamps:"):
        assert HTML.count(key) == 2, key


def test_every_old_tool_has_a_step():
    tools = set(re.findall(r'\["(\w+)","[\w]+","(?:hmt|sheet|furn)"', _steps()))
    tools |= {"erase", "more"}  # PE_ALWAYS: in every step
    for old in ("select", "room", "outside", "stairs", "hull", "zone", "iwall", "door", "walls", "furn", "dev", "plan", "erase", "more", "size", "align"):
        assert old in tools, old
    assert 'PE_ALWAYS=[["erase","trash","hmt"],["more","more","sheet"]]' in HTML
    # size and floor position live in step 1, not twice in "More"
    more = HTML[HTML.index('if(E.sheet==="more"){var it=') :]
    more = more[: more.index("];")]
    assert '["size",' not in more and '["align",' not in more


def test_last_step_is_stored_safely_and_a_new_house_starts_at_step_1():
    get = HTML[HTML.index("function peStepGet(E,m)") : HTML.index("function peStepSet(")]
    assert 'try{v=localStorage.getItem("bifrost.peStep");}catch(er){}' in get
    assert '!(m&&m.rooms&&m.rooms.length)?"floors"' in get
    st = HTML[HTML.index("function peStepSet(E,k)") : HTML.index("function peToolBtn(")]
    assert 'try{localStorage.setItem("bifrost.peStep",k);}catch(er){}' in st and "PE_STEP_KEYS.indexOf(k)<0)return" in st


def test_step_bar_view_menu_and_next_button():
    assert 'role="tablist" aria-label="\'+esc(t("pe_steps"))' in HTML and 'role="tab" class="pe-ws' in HTML
    assert 'document.querySelectorAll("[data-pews]")' in HTML  # own attribute: data-pestep is the grid step
    assert 'id="peView" aria-label="' in HTML and 'id="pe3d"' in HTML and 'id="peSee"' in HTML and 'id="peViewNames"' in HTML
    assert HTML.count('id="pe3d"') == 1 and HTML.count('id="peSee"') == 1  # moved, not doubled
    assert "pe-next" in HTML and 't("pe_next")' in HTML
    assert "function peStepsDone(E,m,count,names,lay)" in HTML and "peGuide(d,fl,m,E,count,names,lay)+" not in HTML
    assert "@media (max-width:700px){.pe-ws:not(.on) .pe-wt{display:none}" in HTML  # phone: numbers for the other steps
