from manimind.canvas import texsvg


def test_parts_are_colour_tagged_and_display_colours_are_lifted():
    tex, tags, colors = texsvg.tag_parts(r"[[a:2]][[x:x]]+[[l:\color{#F08D85}\lambda]]")
    assert tags == {"#000001": "a", "#000002": "x", "#000003": "l"}
    assert colors == {"l": "#F08D85"}
    assert "\\color{#" not in tex and tex.count("\\color[RGB]") == 3


def test_three_digit_fills_from_dvisvgm_are_expanded():
    assert texsvg._hex("#001") == "#000011"
    assert texsvg._hex("#00000a") == "#00000A"


def test_real_latex_glyphs_keep_their_tags():
    data = texsvg.compile_all({"f": {"tex": r"[[a:2]][[x:x]][[m:{}-{}]][[y:y]]=[[l:\color{#F08D85}\lambda]]"}})
    f = data["formulas"]["f"]
    assert {it["pid"] for it in f["items"]} >= {"a", "x", "m", "y", "l"}
    assert f["colors"] == {"l": "#F08D85"} and f["width"] > 0 and f["height"] > 0
    assert all(d.startswith("M") for d in data["glyphs"].values())
