# -*- coding: utf-8 -*-
"""tips_trim —— 家长栏去骨架（渲染层，幂等）

问题：157 课家长栏是同一副四步骨架——一、勘俗见／二、现代对照／
三、承接常变主线／四、承接教与学二分／接上选择力练习。
其中三、四两节的话几乎逐课复制（「常／变」「教／学二分」），与课文无关。

做法：
  1. 删「承接常变主线」「承接教与学二分」两节——骨架只留「勘俗见」一节；
  2. 「勘俗见」「现代对照」及他节照旧，各课内容本来就不同；
  3. 选择力练习保留，去掉「承接」二字，改为「练一练：」；
  4. 删后不足两节者，从被删节里取最长的一节补回，免页面过空。
"""
import re

GENERIC = re.compile(r'承接?常变|承接?教与学|常变主线|教与学二分')
PRACTICE = re.compile(r'^承接?选择力练习[：:]')

_CACHE = {}


def _text(t):
    return t[1] if isinstance(t, (tuple, list)) else str(t)


def _tag(t):
    return t[0] if isinstance(t, (tuple, list)) else ''


def _rebuild(t, new_text):
    if isinstance(t, (tuple, list)):
        return (t[0], new_text)
    return new_text


def apply_tips(tips):
    if not tips:
        return tips
    keep, dropped = [], []
    for t in tips:
        s = _text(t)
        if GENERIC.search(s):
            dropped.append(t)
            continue
        if PRACTICE.match(s):
            t = _rebuild(t, '练一练：' + PRACTICE.sub('', s))
        keep.append(t)
    if len(keep) < 2 and dropped:
        best = max(dropped, key=lambda x: len(_text(x)))
        keep.append(best)
    return keep


def audit(tips):
    return sum(1 for t in (tips or []) if GENERIC.search(_text(t)))
