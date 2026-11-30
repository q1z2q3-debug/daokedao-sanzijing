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
    3:  {'adult': ['善端如种，熟则成谷，不熟则不如稗草'],
         'kid':   ['断了不接，才叫“迁”']},
    4:  {'adult': ['专不是能力之少，是能力之成'],
         'kid':   ['会五样都差一点，不如一样拿得出手']},
    6:  {'adult': ['先有其人，后有其法'],
         'kid':   ['它是大人先站稳，孩子照着长']},
    7:  {'adult': ['名是德之影，不是德本身'],
         'kid':   ['他不是为了让人夸，才去教孩子的']},
    9:  {'adult': ['所争在“守不守标准”，不在“罚不罚”'],
         'kid':   ['严是标准不随便改']},
    10: {'adult': ['此句言“失宜”，不言“有罪”'],
         'kid':   ['学习最先长的是自己']},
    11: {'adult': ['少年植基，是成本最低的成长路径'],
         'kid':   ['现在这个时候，土最松，根最容易扎']},
    12: {'adult': ['玉之美本在璞中，雕琢之功在于去瑕，而非造美'],
         'kid':   ['玉的温润质地，本来就在石头里面']},
    13: {'adult': ['良知本有，但良知易被习气遮蔽'],
         'kid':   ['学习知义，也不是背一大堆规矩来束缚自己']},
    14: {'adult': ['始于敬、始于体恤，不是依附式的盲从'],
         'kid':   ['人伦从来是双向的，不是单方面的要求']},
    15: {'adult': ['儒家原初之礼，内核是节制与敬畏'],
         'kid':   ['礼仪的根，是内心的敬重']},
    16: {'adult': ['孝是双向滋养，不是单向的付出与索取'],
         'kid':   ['九岁的黄香，心里非常疼惜父亲']},
    17: {'adult': ['一时善待容易，长久不变很难'],
         'kid':   ['这份体恤不是一时表演，要安放在日常，长久坚持']},
    18: {'adult': ['在私欲升起的当下，能够觉察、能够收敛自我中心'],
         'kid':   ['在本能想要争抢的那一瞬间，他看见了身边的兄长与幼弟']},
    21: {'adult': ['「数」不只是计算，是万物的秩序、节律、分寸'],
         'kid':   ['数和文，都只是工具']},
    22: {'adult': ['一切繁复，皆从一个本源次第展开'],
         'kid':   ['万物都是从微小的起点，一步步积累、推演开来']},
    23: {'adult': ['推演可以无穷，根基不能丢失'],
         'kid':   ['再宏大的万千，源头都只是那个小小的「一」']},
    25: {'adult': ['外有天光，内有心光'],
         'kid':   ['天地自有恒定的节律']},
    26: {'adult': ['前者言「在上者立范」，后者言「在下者服从」'],
         'kid':   ['三纲非三张网，是三处「谁先立其范」的分位']},
    27: {'adult': ['一切事物都有生发、壮大、成熟、归藏四个阶段'],
         'kid':   []},
    28: {'adult': ['轨迹循环，生机日新'],
         'kid':   ['一次进步、一次收获，不是终点']},
    29: {'adult': ['四方是相对参照系统'],
         'kid':   ['四方本身没有好坏']},
    30: {'adult': ['中是基准本体，不是两边讨好的妥协'],
         'kid':   ['中是不动的原点，是标定一切方位的枢纽']},
    31: {'adult': ['五行是动态的象模型'],
         'kid':   ['五类最基础的能量形态']},
    33: {'adult': ['本源是气化时序标记'],
         'kid':   ['甲，如同种子破土，是一轮生机的开端']},
    34: {'adult': ['本源是时空气化的细分模型'],
         'kid':   ['子是阳气悄悄在地下萌发']},
    35: {'adult': ['黄道为天象之中道'],
         'kid':   ['全都锚在这条太阳的轨迹上']},
    36: {'adult': ['黄道为动、主时序生灭'],
         'kid':   ['赤道横向环绕正中，不偏不倚']},
    37: {'adult': ['是边界、是临界点，是转化之机'],
         'kid':   ['温热到极点，便向另一头转化']},
    39: {'adult': ['冷热有节、不偏不极'],
         'kid':   ['西边是高原，东边是大海']},
    40: {'adult': ['水主流通、潜藏、归藏'],
         'kid':   ['这四条大河，就是大地的血脉']},
    41: {'adult': ['从万千水流中提取主干，建立秩序框架'],
         'kid':   ['主干定，则支流有序']},
    42: {'adult': ['中岳为土德，居枢纽'],
         'kid':   ['五岳分立五方']},
    43: {'adult': ['名是舟筏，载我们通达义理，不可执筏为岸'],
         'kid':   ['名号是标识，不是山岳本身']},
    44: {'adult': ['界线是治理方便，不可执为实有'],
         'kid':   ['恒定的是天地山河，变动的是人设立的治理框架']},
    45: {'adult': ['数字本身也是为教化整合出来的口径'],
         'kid':   ['重新划定边界、调整建制、设置特殊权限']},
    46: {'adult': ['四民重在分工相济'],
         'kid':   ['每一份职业，都是社会分工里的一环，彼此相依']},
    47: {'adult': ['业是假名，良是心行'],
         'kid':   ['踏实尽责、心存厚道，就是这个时代的「良」']},
    48: {'adult': ['五常是「用」，本心是「体」'],
         'kid':   ['这五样，不是用来向外评判别人的标尺，是拿来关照自己的心']},
    50: {'adult': ['本自具足，缘来则显，缘散则隐'],
         'kid':   ['它们顺着自己的本性生长，不强求、不攀比']},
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
    if re.search(r'<mark>(?:(?!</mark>).)*' + re.escape(frag), html):
        return html, True  # 已在这处 <mark> 里，幂等跳过
    pat = re.compile(_pat(frag))
    hits = list(pat.finditer(html))
    if not hits:
        return html, False  # 本页无此句：记缺失，不改页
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
