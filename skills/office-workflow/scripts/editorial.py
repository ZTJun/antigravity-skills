"""Local, non-destructive cues. No excerpts or automatic editorial changes."""

import re

REASONS = {
    "DEFENSIVE_PROSE": "可能是泛化的保留意见；核对具体适用范围或缺失证据",
    "PARENTHETICAL_OVERUSE": "多处括注；检查必要条件能否融入主句，保留引用和术语",
    "PROCESS_LEAKAGE": "含实现路径；核对读者是否需要定位文件或复现步骤",
    "REDUNDANT_SUBTITLE": "副标题重复标题；核对是否需要额外限定或可留白",
    "DUPLICATE_MESSAGE": "同页文本框内容重复；检查是否为必要的对照或导航",
}


def warning(rule, **location):
    return {
        **location,
        "rule": rule,
        "reason": REASONS[rule],
        "severity": "warning",
        "autofix": False,
    }


def prose(text, **location):
    text = re.sub(
        r'`[^`]*`|https?://[^\s，。；]+|“[^”]*”|‘[^’]*’|「[^」]*」|『[^』]*』|"[^"\n]*"',
        " ",
        text,
    )
    if re.search(
        r"(?:仍需|还需|应|需要)结合(?:具体|实际)情况(?:综合|具体|进一步)?(?:判断|分析|考量)",
        text,
    ):
        yield warning("DEFENSIVE_PROSE", **location)
    notes = re.findall(r"（[^（）\n]*）|\([^()\n]*\)", text)
    if sum(bool(re.search(r"[\u3400-\u9fff]", note)) for note in notes) >= 2:
        yield warning("PARENTHETICAL_OVERUSE", **location)
    if re.search(
        r"[/\\][\w.-]+\.(?:py|js|tsx?|yaml|yml|json|ipynb|cpp|java|toml)(?![A-Za-z0-9])",
        text,
    ):
        yield warning("PROCESS_LEAKAGE", **location)


def repeated_shapes(blocks, **location):
    titles = {
        text: i for i, role, text in blocks if role in ("title", "ctrTitle") and text
    }
    seen = {}
    for i, role, text in blocks:
        if role == "subTitle" and text in titles:
            yield warning(
                "REDUNDANT_SUBTITLE", **location, shape=i, other_shape=titles[text]
            )
        elif text in seen and len(text) >= 6:
            yield warning(
                "DUPLICATE_MESSAGE", **location, shape=i, other_shape=seen[text]
            )
        else:
            seen[text] = i
