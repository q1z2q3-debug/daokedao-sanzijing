# -*- coding: utf-8 -*-
"""chain_head —— 次第链条开头去模板（v3.29）

口径：64 课一律以「次第链条继续延伸：……」起句，属套模板。此处按课号轮换六种
起句，仍只续最近三句，不重列全序。渲染层替换，原文数据不动，幂等。
"""
import re

OLD = '次第链条继续延伸：'
HEADS = (
 '上承前课，此处接最近三句：',
 '承上三句，序次如下：',
 '前文既已点过，此处再走三步：',
 '接着往下，这一课接的是：',
 '顺着前课看下去：',
 '这里只补最近三句，不再重列：',
)


def apply(html, n=None):
    if OLD not in html:
        return html
    key = int(n) if n is not None else 0
    head = HEADS[key % len(HEADS)]
    return html.replace(OLD, head)
