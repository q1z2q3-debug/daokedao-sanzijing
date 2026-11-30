# -*- coding: utf-8 -*-
"""版式 v1.1 · 一处亮（浅赭底 mark）标注表与注入器。

规矩（见 tools/SPEC-v1.1-版式参数.md 第二节）：
  1. 每页 ≤3 处；成人页 ≤2、少儿页 ≤2。
  2. 只标「可直接背下的一句断语」，8–30 字，不跨句号；不标术语堆叠、引文、注释、存疑。
  3. 一处只标一句，宁少勿滥；多数课不必标满。

先标 20 个核心课定调，再按同一把尺铺其余课。表在 TABLE，一处一行，改表即改全书。

用法：
  python3 tools/marks_v11.py docs/lesson01.html docs/lesson02.html   # 就地注入
  python3 tools/marks_v11.py --report docs/book.html                 # 只报命中，不写
"""
import io
import os
import re
import sys

CN = '零一二三四五六七八九'

TABLE = {
    1:  {'adult': ['唯有人，天生带着长出自觉利他之善的禀赋'],
         'kid':   ['我照顾我自己，也看得见别人']},
    2:  {'adult': ['人在禀赋上大体相近，在分化上相去甚远'],
         'kid':   ['不一样，不是不好']},
    5:  {'adult': ['以可见之断，喻不可见之断'],
         'kid':   ['宁可慢，不要断']},
    8:  {'adult': ['过是缺位（omission），不是作恶（commission）'],
         'kid':   ['只浇水，不引路，苗也会长']},
    19: {'adult': ['原典孝悌的底色是双向的仁德互动'],
         'kid':   ['良知与宽厚，先在家里的长幼相处里练习']},
    20: {'adult': ['儒家的本意是本末之辨，不是有无之辨'],
         'kid':   ['它讲的是根基先后']},
    24: {'adult': ['不是人高于天地，而是人道'],
         'kid':   ['人的位置，是承接天地的生机']},
    32: {'adult': ['数是象背后的条理、位次、节律'],
         'kid':   ['数，是规律，不是死板的定局']},
    38: {'adult': ['坐标原点一变，方位就变'],
         'kid':   ['方位背后，是气化的差别']},
    49: {'adult': ['仁是恻隐之本，是德的源头'],
         'kid':   ['所谓不乱，是体用不乱']},
    73: {'adult': ['人所同，是人人用得上，不是人人一个样'],
         'kid':   ['没有一样是单方面压着另一方的']},
    79: {'adult': ['修学、讲究，是去蔽，不是增益'],
         'kid':   ['认字、断句，只是入门的工具']},
    81: {'adult': ['它是一部对话集'],
         'kid':   ['善言，是对症的提点，不是死板的规矩']},
    83: {'adult': ['大本有定，作用无执'],
         'kid':   ['不要把中庸当成圆滑']},
    84: {'adult': ['以修身作为枢纽根基'],
         'kid':   ['不是先去拯救世界，再回头管自己']},
    90: {'adult': ['诗是劝，春秋是裁'],
         'kid':   ['温柔敦厚，不是无原则的姑息']},
    93: {'adult': ['一面向经世，一面向上穷源'],
         'kid':   ['有为而不执着，归静而不消极']},
    150: {'adult': ['兴衰之因，从来不是单线'],
          'kid':   ['治乱是外相，人心是内因']},
    189: {'adult': ['把成就从「个人传奇」转为「可归之类型」'],
          'kid':   ['把「传奇」降为「路」']},
    201: {'adult': ['戒是防其毁，勉是促其琢'],
          'kid':   ['「当心」是别走错路']},
}

MAX_PER_PAGE = 3
MAX_KINDS = {'adult': 2, 'kid': 2}
_NO = re.compile(r'第\s*(零|一|二|三|四|五|六|七|八|九|十|百)+\s*课')
_DIG = {'零': 0, '一': 1, '二': 2, '三': 3, '四': 4,
        '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}


def cn2int(s):
    s = s.strip()
    if s == '十':
        return 10
    total, unit = 0, 0
    if '百' in s:
        a, s = s.split('百', 1)
        total += (_DIG[a] if a else 1) * 100
        unit = 1
    if '十' in s:
        a, s = s.split('十', 1)
        total += (_DIG[a] if a else 1) * 10
    tail = s if s else ''
    return total + (_DIG[tail] if tail else 0)


def _pat(frag):
    """字间允许夹标签，用来在已渲染 HTML 里找句子。"""
    return ''.join(re.escape(c) + r'(?:<[^>]+>)?' for c in frag)


def mark_text(s, frag):
    """数据层用：纯文本串里把句子包成 <mark>；须恰一次。"""
    if '<mark>%s</mark>' % frag in s:
        return s, True
    if s.count(frag) != 1:
        return s, False
    return s.replace(frag, '<mark>%s</mark>' % frag, 1), True


def mark_html(html, frag):
    """静态页用：已渲染 HTML 里按字找句，跨标签也能标。"""
    if '<mark>%s</mark>' % frag in html:
        return html, True
    pat = re.compile(_pat(frag))
    hits = list(pat.finditer(html))
    if len(hits) != 1:
        return html, len(hits) == 1
    m = hits[0]
    return html[:m.start()] + '<mark>' + m.group(0) + '</mark>' + html[m.end():], True


def for_lesson(no, kind):
    return (TABLE.get(no) or {}).get(kind, [])[:MAX_KINDS[kind]]


def apply_page(html, no, misses=None):
    """把一页（少儿＋成人同块或单块）按表注入；幂等。"""
    misses = misses if misses is not None else []
    adult_at = html.find('<div class="adult"')
    kid, adult = (html, '') if adult_at < 0 else (html[:adult_at], html[adult_at:])
    for kind, part in (('kid', kid), ('adult', adult)):
        n = 0
        for frag in for_lesson(no, kind):
            if n >= MAX_KINDS[kind]:
                break
            part, ok = mark_html(part, frag)
            if not ok:
                misses.append('第%d课 %s：未命中唯一位置「%s」' % (no, kind, frag))
            else:
                n += 1
        if kind == 'kid':
            kid = part
        else:
            adult = part
    out = kid + adult
    if out.count('<mark>') > MAX_PER_PAGE:
        misses.append('第%d课 单页 mark 超过 %d 处' % (no, MAX_PER_PAGE))
    return out


def lesson_of_html(html):
    m = re.search(r'class="lesson-no">([^<]{2,30})<', html)
    if m:
        n = _NO.search(m.group(1).replace(' ', ''))
        if n:
            return cn2int(n.group(1))
    m = _NO.search(html)
    return cn2int(m.group(1)) if m else None


def apply_file(path, write=True):
    html = open(path, encoding='utf-8').read()
    no = lesson_of_html(html)
    if no is None:
        return 0, html.count('<mark>'), ['未能识别课号']
    misses = []
    new = apply_page(html, no, misses)
    hits = new.count('<mark>') - html.count('<mark>')
    if write and new != html:
        with io.open(path, 'w', encoding='utf-8') as f:
            f.write(new)
    return hits, new.count('<mark>'), misses


def main(argv):
    report = '--report' in argv
    files = [a for a in argv if not a.startswith('--')]
    bad = 0
    for p in files:
        hits, total, misses = apply_file(p, write=not report)
        print('%-32s +%d，现 %d' % (os.path.basename(p), hits, total))
        for m in misses:
            bad += 1
            print('  ! ' + m, file=sys.stderr)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
