"""Markdown → 微信小程序 rich-text 节点数组。

安全约束（服务端清洗，不依赖前端）：
- 丢弃 script / style / iframe / object / embed 等标签及其内容；
- 丢弃所有 on* 事件属性（如 onclick、onload）；
- 丢弃外链图片（http://、https://、// 开头的 src），只保留 data: 图片；
- 标签与属性走白名单，未知标签不生成节点。
只用标准库实现，不引入额外依赖。
"""
from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any

ALLOWED_TAGS = {
    "p", "span", "div", "strong", "b", "em", "i", "u", "code", "pre",
    "blockquote", "ul", "ol", "li", "a", "img", "br", "hr",
    "h1", "h2", "h3", "h4", "h5", "h6",
}
VOID_TAGS = {"br", "hr", "img"}
DROP_WITH_CONTENT = {"script", "style", "iframe", "object", "embed", "form", "input", "button"}
ALLOWED_ATTRS: dict[str, set[str]] = {
    "a": {"href", "title"},
    "img": {"src", "alt"},
}

_BLOCK_DROP = re.compile(
    r"<\s*(script|style|iframe|object|embed)\b[^>]*>.*?<\s*/\s*\1\s*>",
    re.IGNORECASE | re.DOTALL,
)
_OPEN_DROP = re.compile(
    r"<\s*(script|style|iframe|object|embed)\b[^>]*>", re.IGNORECASE
)
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_UL_ITEM = re.compile(r"^\s*[-*+]\s+(.*)$")
_OL_ITEM = re.compile(r"^\s*\d+[.)]\s+(.*)$")

_INLINE = re.compile(
    r"""
    (?P<img>!\[(?P<alt>[^\]]*)\]\((?P<src>[^)\s]*)\))
  | (?P<link>\[(?P<ltext>[^\]]*)\]\((?P<href>[^)\s]*)\))
  | (?P<code>`(?P<ctext>[^`]+)`)
  | (?P<strong>\*\*(?P<stext>.+?)\*\*)
  | (?P<em>\*(?P<etext>[^*]+)\*)
  | (?P<html><(?P<tag>/?[a-zA-Z][^>]*)>)
    """,
    re.VERBOSE | re.DOTALL,
)


def _is_external_url(url: str) -> bool:
    u = (url or "").strip().lower()
    return u.startswith("http://") or u.startswith("https://") or u.startswith("//")


def _text(value: str) -> dict[str, Any]:
    return {"type": "text", "text": value}


def _node(name: str, children: list[dict[str, Any]] | None = None,
          attrs: dict[str, str] | None = None) -> dict[str, Any]:
    return {"name": name, "attrs": attrs or {}, "children": children or []}


class _Sanitizer(HTMLParser):
    """HTML 片段 → 白名单节点；on* 属性、外链图片、危险标签一律丢弃。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root: list[dict[str, Any]] = []
        self.stack: list[dict[str, Any]] = []
        self.skip_depth = 0

    def _cur(self) -> list[dict[str, Any]]:
        return self.stack[-1]["children"] if self.stack else self.root

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in DROP_WITH_CONTENT:
            self.skip_depth += 1
            return
        if tag not in ALLOWED_TAGS:
            return
        clean: dict[str, str] = {}
        for key, value in attrs:
            key = (key or "").lower()
            if key.startswith("on"):
                continue
            if key in ALLOWED_ATTRS.get(tag, set()):
                clean[key] = value or ""
        if tag == "img" and _is_external_url(clean.get("src", "")):
            return
        if tag == "a" and clean.get("href", "").strip().lower().startswith("javascript:"):
            clean.pop("href", None)
        node = _node(tag, [], clean)
        self._cur().append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in DROP_WITH_CONTENT:
            if self.skip_depth:
                self.skip_depth -= 1
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["name"] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data: str) -> None:
        if self.skip_depth or not data:
            return
        self._cur().append(_text(data))


def sanitize_html(fragment: str) -> list[dict[str, Any]]:
    """清洗一段 HTML，返回节点数组。"""
    if not fragment:
        return []
    parser = _Sanitizer()
    parser.feed(fragment)
    parser.close()
    return _prune(parser.root)


def _prune(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for node in nodes:
        if "type" in node:
            if node.get("text"):
                out.append(node)
            continue
        node["children"] = _prune(node.get("children", []))
        if node["children"] or node["name"] in VOID_TAGS:
            out.append(node)
    return out


def _inline_nodes(text: str) -> list[dict[str, Any]]:
    """行内解析：**粗体**、*斜体*、`代码`、链接、图片、原始 HTML 标签。"""
    out: list[dict[str, Any]] = []
    pos = 0
    for m in _INLINE.finditer(text):
        if m.start() > pos:
            out.append(_text(text[pos:m.start()]))
        pos = m.end()
        if m.group("img"):
            src = m.group("src") or ""
            if _is_external_url(src):
                continue  # 外链图片直接丢弃
            out.append(_node("img", [], {"src": src, "alt": m.group("alt") or ""}))
        elif m.group("link"):
            href = m.group("href") or ""
            attrs = {} if href.strip().lower().startswith("javascript:") else {"href": href}
            out.append(_node("a", [_text(m.group("ltext") or "")], attrs))
        elif m.group("code"):
            out.append(_node("code", [_text(m.group("ctext"))]))
        elif m.group("strong"):
            out.append(_node("strong", _inline_nodes(m.group("stext"))))
        elif m.group("em"):
            out.append(_node("em", _inline_nodes(m.group("etext"))))
        elif m.group("html"):
            out.extend(sanitize_html(m.group(0)))
    if pos < len(text):
        out.append(_text(text[pos:]))
    return [n for n in out if n.get("text") or "name" in n]


def _is_block_start(line: str) -> bool:
    s = line.strip()
    return (
        not s
        or s.startswith("```")
        or s.startswith("#")
        or s.startswith(">")
        or s.startswith("<")
        or bool(_UL_ITEM.match(line))
        or bool(_OL_ITEM.match(line))
    )


def to_rich_text(markdown: str) -> list[dict[str, Any]]:
    """把 Markdown 转成小程序 rich-text 节点数组。"""
    if not markdown or not markdown.strip():
        return []
    text = markdown.replace("\r\n", "\n").replace("\r", "\n")
    text = _BLOCK_DROP.sub("", text)
    text = _OPEN_DROP.sub("", text)

    lines = text.split("\n")
    nodes: list[dict[str, Any]] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue

        if line.strip().startswith("```"):
            body: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            nodes.append(_node("pre", [_node("code", [_text("\n".join(body))])]))
            continue

        m = _HEADING.match(line)
        if m:
            nodes.append(_node(f"h{len(m.group(1))}", _inline_nodes(m.group(2).strip())))
            i += 1
            continue

        if line.lstrip().startswith(">"):
            body = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                body.append(lines[i].lstrip()[1:].strip())
                i += 1
            nodes.append(_node("blockquote", [_node("p", _inline_nodes(" ".join(body)))]))
            continue

        if _UL_ITEM.match(line) or _OL_ITEM.match(line):
            ordered = bool(_OL_ITEM.match(line)) and not _UL_ITEM.match(line)
            items: list[dict[str, Any]] = []
            pattern = _OL_ITEM if ordered else _UL_ITEM
            while i < len(lines) and pattern.match(lines[i]):
                items.append(_node("li", _inline_nodes(pattern.match(lines[i]).group(1).strip())))
                i += 1
            nodes.append(_node("ol" if ordered else "ul", items))
            continue

        if line.lstrip().startswith("<"):
            body = []
            while i < len(lines) and lines[i].lstrip().startswith("<"):
                body.append(lines[i])
                i += 1
            nodes.extend(sanitize_html("\n".join(body)))
            continue

        body = []
        while i < len(lines) and not _is_block_start(lines[i]):
            body.append(lines[i].strip())
            i += 1
        nodes.append(_node("p", _inline_nodes(" ".join(body))))

    return _prune(nodes)


def collect_node_names(nodes: list[dict[str, Any]]) -> set[str]:
    names: set[str] = set()
    for node in nodes:
        if "name" in node:
            names.add(node["name"])
            names |= collect_node_names(node.get("children", []))
    return names


def collect_attr_keys(nodes: list[dict[str, Any]]) -> set[str]:
    keys: set[str] = set()
    for node in nodes:
        if "name" in node:
            keys |= set(node.get("attrs", {}).keys())
            keys |= collect_attr_keys(node.get("children", []))
    return keys


__all__ = [
    "to_rich_text",
    "sanitize_html",
    "collect_node_names",
    "collect_attr_keys",
    "ALLOWED_TAGS",
    "ALLOWED_ATTRS",
]
