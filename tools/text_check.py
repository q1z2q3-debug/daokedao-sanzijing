# -*- coding: utf-8 -*-
"""正文机检（以渲染后的 docs/book.html 为准）—— 常态回归用。

用法：python3 tools/text_check.py [html路径]
检查项（全部须 0 违例）：
  1 存疑：每课 3 条，每条含可查对象（传世文献／简帛／石经／注疏／条约／统计）
  2 存疑块互不重复（重编课次后曾出现整块错挂，见 v3.34）
  3 丙栏：条目 ≤80 字，且含书名《》或篇名〈〉（乙级）
  4 少儿页：零学术术语（般若／自性／假名／名相／缘起／空性／本体／体用／相待／因缘／法相／无明）
  5 正文不得引内部文档（CHANGELOG／SPEC／tools 路径）
退出码：0 全过，1 有违例。
"""
import html as H
import re
import sys

P = sys.argv[1] if len(sys.argv) > 1 else 'docs/book.html'
DOUBT = re.compile(r'《[^》]{1,60}》|公元|世纪|甲骨|简|帛|墓|遗址|版本|异文|注疏|文献|'
                   r'记载|出土|统计|数据|本作|一作|碑|敦煌|篇|卷')
BAN = ('般若', '自性', '假名', '名相', '缘起', '空性',
       '本体', '体用', '相待', '因缘', '法相', '无明')
INTERNAL = re.compile(r'CHANGELOG|SPEC[- ]?v|tools/[a-z_]+\.(py|json|md)')


def strip(t):
    t = re.sub(r'<br\s*/?>', '\n', t)
    t = re.sub(r'<[^>]+>', '', t)
    return re.sub(r'\s+', ' ', H.unescape(t)).strip()


def main():
    h = open(P, encoding='utf-8').read()
    idx = [m.start() for m in re.finditer(r'<div class="page(?: long)?"', h)] + [h.rindex('</body>')]
    pages = [h[idx[i]:idx[i + 1]] for i in range(len(idx) - 1)]
    kid, doubt, block = {}, {}, {}
    cur = None
    for pg in pages:
        m = re.search(r'id="k(\d+)"', pg[:150])
        if m:
            cur = int(m.group(1))
        if not cur:
            continue
        if '<div class="adult">' in pg:
            doubt[cur] = pg[pg.find('<div class="adult">'):]
        else:
            kid[cur] = pg
    fails = 0
    # 1/2 存疑
    total, bad, sig = 0, [], {}
    for n, ad in sorted(doubt.items()):
        a = ad.find('<div class="doubt">')
        if a < 0:
            continue
        seg = ad[a:]
        fo = seg.find('<div class="folio"')
        seg = seg[:fo] if fo > 0 else seg
        items = [strip(x) for x in re.findall(r'<p>(.*?)</p>', seg, re.S)]
        total += len(items)
        if len(items) != 3:
            bad.append((n, '条数 %d' % len(items)))
        for x in items:
            if not DOUBT.search(x):
                bad.append((n, '失锚：' + x[:30]))
        sig.setdefault(re.sub(r'\s+', '', H.unescape(re.sub(r'<[^>]+>', '', seg))), []).append(n)
        if INTERNAL.search(ad):
            bad.append((n, '引内部文档'))
    print('存疑 %d 条；违例 %d' % (total, len(bad)))
    for x in bad[:10]:
        print('   ', x)
    fails += len(bad)
    dup = [v for v in sig.values() if len(v) > 1]
    print('存疑块重复组 %d %s' % (len(dup), dup[:6]))
    fails += len(dup)
    # 3 丙栏
    sys.path.insert(0, 'tools')
    import west_v33 as W
    over = nobook = 0
    for n in doubt:
        for p in (W.WEST.get(n) or []):
            x = re.sub(r'<[^>]+>', '', W.cited(p))
            if len(x) > 80:
                over += 1
            if not ('《' in x or '〈' in x):
                nobook += 1
    print('丙栏超 80 字 %d；无书名/篇名 %d' % (over, nobook))
    fails += over + nobook
    # 4 少儿页术语
    kb = [(n, [w for w in BAN if w in H.unescape(re.sub(r'<[^>]+>', '', pg))])
          for n, pg in kid.items()]
    kb = [x for x in kb if x[1]]
    print('少儿页术语 %d %s' % (len(kb), kb[:4]))
    fails += len(kb)
    print('合计违例 %d' % fails)
    return 0 if fails == 0 else 1


sys.exit(main())
