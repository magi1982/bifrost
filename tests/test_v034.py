"""0.34: one symbol size on every screen, the right pane follows the selection, fixed window depth, motion coverage."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
GUI = (ROOT / "tools" / "gui_check.py").read_text(encoding="utf-8")


def test_symbol_size_comes_from_the_real_width():
    assert "function hmFixU" in HTML and "vb.width/r" in HTML
    assert "function bindMap(){hmFixU();" in HTML  # after every render
    assert 'window.addEventListener("resize",function(){clearTimeout(V4.ruz)' in HTML  # after a window change
    assert 'box.classList.toggle("pe-pannable",z>1);hmFixU(box);' in HTML  # after a zoom step
    assert "hmFixU(box);peGeoSync();" in HTML  # after a redraw while dragging


def test_counters_are_scaled_and_unknown_devices_share_one_disc():
    assert '<text class="hmgwn" x="13" y="-11">' in HTML and '<text class="hmgwn" x="\'+(v.x' not in HTML
    assert "Math.hypot(c.x-r.pos.x,c.y-r.pos.y)<0.6" in HTML and 'class="hmgwn unkn"' in HTML


def test_windows_keep_their_depth():
    assert "0.75*k/base:sc" in HTML and "scale('+sc.toFixed(3)+','+sy.toFixed(3)+')" in HTML


def test_right_pane_follows_tool_and_selection():
    for part in ("function peSide", "function peOverview", "function peGeoRow", "function peGeoSync", 'data-pegeo="', "pe-detail has-sel", "E.placing=true", "E.placing=false"):
        assert part in HTML, part
    assert "peTree(d,fl,m,E)+peTray(d,fl,m,E)" not in HTML  # no device list with "Select" any more
    assert "@media (max-width:600px){.pe-side2 .pe-detail.has-sel{position:fixed" in HTML  # a sheet on the phone
    assert "E.sel=dg.hit" in HTML  # a tap selects in every tool


def test_motion_coverage_only_for_the_selected_sensor():
    assert "if(!sel&&!E.showCov)return;" in HTML and 'id="peShowCov"' in HTML and ".pe-cover.far" in HTML


def test_texts_and_gui_check():
    for key in ("pe_tap_obj", "pe_ov_rooms", "pe_geo", "pe_geo_w", "pe_geo_h", "pe_st_link", "pe_show_cov", "pe_gw_learned"):
        assert HTML.count(key + ":") == 2, key
    assert "ICON_MAX = 32" in GUI and "2560" in GUI and '"resized"' in GUI
