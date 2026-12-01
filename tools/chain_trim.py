# -*- coding: utf-8 -*-
"""chain_trim —— 「次第链条」减重（渲染层，幂等）

问题：第 4 节「和前面课程的张力」常有一整段把此前每一句原文以「→」串成一长链，
到中后段时长度逾千字、信息量趋零（曾见于 159 课）。

做法：凡单个 <p> 内含 6 个以上「→」者，只留最后三环，前面加一句说明。
全链仍可查第 1 课总表，故不损内容，只去冗余。
"""
import re

_P = re.compile(r'<p\b[^>]*>(.*?)</p>', re.S)
SPLIT = '→'


def _trim(m):
    body = m.group(1)
    body = body.replace('&gt;', '>')
    if body.count(SPLIT) < 6:
        return m.group(0)
    parts = [x.strip() for x in body.split(SPLIT) if x.strip()]
    if len(parts) < 7:
        return m.group(0)
    tail = ' → '.join(parts[-4:])
    new = '次第只续最近四句（全链见第 1 课总表）：' + tail
    return '<p>' + new + '</p>'


LEAD = re.compile(r'<p\b[^>]*>\s*次第链条继续延伸[:：]?\s*</p>', re.S)


def apply(html):
    html = LEAD.sub('', html)
    return _P.sub(_trim, html)
