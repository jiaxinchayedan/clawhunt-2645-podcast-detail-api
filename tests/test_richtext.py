"""验收 4：含 script 标签与 onclick 属性的节目介绍经转换后不含对应节点。"""
from __future__ import annotations

from app.richtext import collect_attr_keys, collect_node_names, to_rich_text


def _find_nodes(nodes, name):
    out = []
    for node in nodes:
        if node.get("name") == name:
            out.append(node)
        out.extend(_find_nodes(node.get("children", []), name))
    return out


def _flatten_text(nodes):
    out = []
    for node in nodes:
        if "type" in node:
            out.append(node.get("text", ""))
        else:
            out.extend(_flatten_text(node.get("children", [])))
    return "".join(out)


def test_script_tag_produces_no_node():
    nodes = to_rich_text("正文段落\n\n<script>alert('x')</script>\n")
    assert "script" not in collect_node_names(nodes)
    assert "alert" not in _flatten_text(nodes)
    assert nodes[0]["name"] == "p"


def test_onclick_attribute_is_dropped():
    nodes = to_rich_text('<p onclick="steal()">点击领取资料</p>')
    assert "onclick" not in collect_attr_keys(nodes)
    assert all(not k.startswith("on") for k in collect_attr_keys(nodes))
    assert "点击领取资料" in _flatten_text(nodes)


def test_inline_onclick_in_paragraph_is_dropped():
    nodes = to_rich_text('这是一段 <span onmouseover="x()">文字</span> 内容')
    keys = collect_attr_keys(nodes)
    assert "onmouseover" not in keys
    assert "文字" in _flatten_text(nodes)


def test_unclosed_script_tag_is_dropped():
    nodes = to_rich_text("开头\n<script src=\"https://evil.example.invalid/x.js\">")
    assert "script" not in collect_node_names(nodes)
    assert "evil.example.invalid" not in _flatten_text(nodes)


def test_external_image_is_dropped_but_data_image_kept():
    nodes = to_rich_text(
        "![外链](https://evil.example.invalid/a.png)\n\n![内嵌](data:image/png;base64,AAA)"
    )
    imgs = _find_nodes(nodes, "img")
    assert len(imgs) == 1
    assert imgs[0]["attrs"]["src"].startswith("data:")
    assert "evil.example.invalid" not in str(nodes)


def test_javascript_link_is_neutralized():
    nodes = to_rich_text("[点我](javascript:alert(1))")
    anchors = _find_nodes(nodes, "a")
    assert anchors and "href" not in anchors[0]["attrs"]


def test_basic_markdown_structure():
    nodes = to_rich_text(
        "# 标题\n\n正文 **粗体** 与 *斜体* 与 `code`\n\n- 列表一\n- 列表二\n\n> 引用\n"
    )
    names = [n.get("name") for n in nodes]
    assert names == ["h1", "p", "ul", "blockquote"]
    assert collect_node_names(nodes) >= {"strong", "em", "code", "li"}


def test_ordered_list_and_code_block():
    nodes = to_rich_text("1. 第一\n2. 第二\n\n```\nprint(1)\n```\n")
    assert nodes[0]["name"] == "ol"
    assert nodes[1]["name"] == "pre"


def test_empty_input_returns_empty_list():
    assert to_rich_text("") == []
    assert to_rich_text("   \n  ") == []


def test_fixture_summary_is_clean():
    """节目 founders-001 的介绍里同时含 script、onclick、外链图片。"""
    nodes = to_rich_text(
        "# 本期要点\n\n<script>alert('x')</script>\n\n"
        "<p onclick=\"steal()\">点击领取资料</p>\n\n"
        "![外链封面](https://evil.example.invalid/a.png)\n"
    )
    assert "script" not in collect_node_names(nodes)
    assert "onclick" not in collect_attr_keys(nodes)
    assert "img" not in collect_node_names(nodes)
