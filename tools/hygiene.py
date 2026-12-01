# -*- coding: utf-8 -*-
"""正文卫生：清掉数据层遗留的「· 」段首符与「X：X」整句重复。

成因：第 79–105 一带课次的段落，早年由「要点：正文」两栏合并时把冒号与正文
各留了一份，成了「· 正文。：正文。」。原文（tools/lessons_*.py）不动，
在成人页合成时清一遍，幂等。
"""


def clean(p):
    s = p.strip()
    if s.startswith('·'):
        s = s.lstrip('·').strip()
    s = s.replace('。：', '：')
    if '：' in s:
        a, b = s.split('：', 1)
        if a.strip().rstrip('。') == b.strip().rstrip('。'):
            s = a.strip().rstrip('。') + '。'
    return s


def clean_list(paras):
    return [clean(x) for x in paras]
