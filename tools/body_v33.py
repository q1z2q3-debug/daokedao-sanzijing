# -*- coding: utf-8 -*-
"""SPEC v3.3 · 体例增量：第三节统一为「中西对照」。

背景：第 26 课以后 158 课的第三节题为「跨典互参（老庄、般若对照）」，
与 SPEC v1.1 §四.3「3–5 家」及各课实际内容不一致；43 课仍作「中西对照」。
裁定（2026-12-01，作者）：**中西为主**，节名全书统一作「中西对照」，
节内四栏：甲 中土一脉（老庄、般若，必）／乙 现代语境（必）／
丙 西学旁证（可略，略则正文首行注明体例）／丁 反向思辨（必）。

本模块只在渲染层改节名与补体例行，不动原文一字，便于逐课回填西学旁证。
"""
import re

TITLE_OLD = '<b class="sec">跨典互参（老庄、般若对照）</b>'
TITLE_NEW = '<b class="sec">中西对照</b>'
NOTE = ('<p class="typo">体例：本课以中土老庄、般若为参，西学旁证从略；'
        '俟补入后此注自去。</p>')

PAT = re.compile(r'<p><b class="sec">跨典互参（老庄、般若对照）</b></p>')
# 另一路源（tuple 式）：节名写在 num 里
PAT2 = re.compile(r'<span class="num">三 · 跨典互参</span>\n    <div class="secbody">\n')
# 另一路的旧毛病：24 课的节标题写进 .num 里，成了灰小字，与 134 课的 .sec 粗题不一致
PAT3 = re.compile(r'<span class="num">([一二三四]) · ([^<]+)</span>\s*<div class="secbody">')


def apply(html):
    """节名统一 + 体例行；已改过的再次调用幂等。"""
    if TITLE_OLD in html:
        html = PAT.sub('<p>%s</p>\n    %s' % (TITLE_NEW, NOTE), html)
    if '三 · 跨典互参' in html:
        html = PAT2.sub('<span class="num">三</span>\n    <div class="secbody">\n    <p><b class="sec">中西对照</b></p>\n    %s' % NOTE,
                        html)
    html = PAT3.sub(lambda m: '<span class="num">%s</span>\n    <div class="secbody">\n    <p><b class="sec">%s</b></p>\n'
                     % (m.group(1), m.group(2).strip()), html)
    return html


if __name__ == '__main__':
    import sys
    for p in sys.argv[1:]:
        s = open(p, encoding='utf-8').read()
        n = s.count(TITLE_OLD)
        open(p, 'w', encoding='utf-8').write(apply(s))
        print('%-24s %d 处' % (p, n))
