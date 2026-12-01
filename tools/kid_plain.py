# -*- coding: utf-8 -*-
"""kid_plain —— 少儿页白话化（渲染层，幂等）

SPEC v3.3 禁令：少儿段不用「般若／自性／假名／名相／因缘」一类学术术语。
本模块只在 <div class="kid"> 区间内改写，原文 tools/lessons_*.py 一字不动。

做法：
 A. 整段处理：含「契合般若范式：佛说X，即非X，是名X」的段落，只留「勘破俗见」原话，
    末尾换一句人话（模板句减重与去术语一并完成）。
 B. 残余术语按语境分词替换（复合词先于单字）。
 C. audit() 收尾校验：术语计数须为 0。
"""
import re

TERMS = ('般若', '自性', '假名', '因缘', '名相', '法相', '无明', '空性')

PLAIN = '换个说法：这句话是人为了方便总结才这样说的；换个地方、换个时候，看法就不一样了。'


def _kid_span(html):
    """返回 kid 区间 (start, end)；用 div 深度配平，不用 <section> 正则。"""
    m = re.search(r'<div class="kid">', html)
    if not m:
        return None
    i = m.end()
    depth = 1
    for tag in re.finditer(r'<div\b|</div>', html[i:]):
        depth += 1 if tag.group(0).startswith('<div') else -1
        if depth == 0:
            return (m.start(), i + tag.start() + 6)
    return None


_P_BLOCK = re.compile(r'(<p\b[^>]*>)(.*?)(</p>)', re.S)
_TAIL = re.compile(r'契合般若范式[:：].*$', re.S)


def _rewrite_p(m):
    body = m.group(2)
    if '契合般若范式' not in body:
        return m.group(0)
    head = _TAIL.sub('', body)
    head = re.sub(r'[，、；：\s]+$', '', head.strip())
    # head 里若还留有「X。契合…」的断裂标点，收一下
    head = head.rstrip('。')
    if head:
        new = head + '。' + PLAIN
    else:
        new = PLAIN
    return m.group(1) + new + m.group(3)


COMPOUND = [
    ('契合般若范式', '换个说法'),
    ('般若范式', '那套「说破名字」的道理'),
    ('应缘而立', '顺着各种条件而立'),
    ('因缘聚合', '条件凑在一起'),
    ('因缘和合', '条件凑在一起'),
    ('因缘一变', '条件一变'),
    ('皆是因缘', '都是条件'),
    ('因缘之器', '顺条件而生的器物'),
    ('因缘', '条件'),
    ('随缘', '跟着条件走'),
    ('名相', '叫法'),
    ('假名', '名字'),
    ('自性', '本性'),
    ('法相', '样子'),
    ('无明', '糊涂'),
    ('空性', '空'),
    ('般若', '这类说法'),
    ('缘聚则兴', '条件凑齐就兴'),
    ('缘散则废', '条件散了就废'),
    ('器相流转', '只是外在样子在变'),
    ('分别相', '分别'),
]


def apply(html):
    span = _kid_span(html)
    if not span:
        return html
    s, e = span
    seg = html[s:e]
    seg = _P_BLOCK.sub(_rewrite_p, seg)
    for a, b in COMPOUND:
        seg = seg.replace(a, b)
    seg = re.sub(r'佛说(.{1,60}?)，即非\1，是名\1。', '', seg)
    return html[:s] + seg + html[e:]


def audit(html):
    span = _kid_span(html)
    if not span:
        return {}
    seg = html[span[0]:span[1]]
    return {t: seg.count(t) for t in TERMS if t in seg}
