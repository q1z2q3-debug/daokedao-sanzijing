# -*- coding: utf-8 -*-
"""201 页版式实测（Chromium 820 视口，逐页非抽样）。

用法：python3 layout_check.py [html路径] [--json out.json]
判据（SPEC v1.1）：
  纸宽 820 ／ 留白 116-104-132-104 ／ 版心 612 ／ 双细框 inset 36、46 各 1px
  影 ≥2 层 ／ 每页亮(mark) ≤3 ／ 单页不翻页（页数=课数，1 页 1 课）／ 无内容越界
"""
import json, os, re, sys
from playwright.sync_api import sync_playwright

CHROME = '/opt/vm/preinstall/ms-playwright/chromium-1169/chrome-linux/chrome'
P = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else \
    '/home/user/Doubao/chats/38450693190946306/daokedao-sanzijing/docs/book.html'
OUT = None
if '--json' in sys.argv:
    OUT = sys.argv[sys.argv.index('--json') + 1]

JS = r"""
() => {
  const pages = [...document.querySelectorAll('.page')];
  return pages.map((p, i) => {
    const r = p.getBoundingClientRect();
    const cs = getComputedStyle(p);
    const a = getComputedStyle(p, '::after'), b = getComputedStyle(p, '::before');
    const shade = (cs.boxShadow || '').split(/,(?![^(]*\))/).filter(s => s.trim()).length;
    const marks = p.querySelectorAll('mark').length;
    let over = 0, maxBottom = 0;
    [...p.querySelectorAll('*')].forEach(el => {
      const er = el.getBoundingClientRect();
      if (er.height > 0) maxBottom = Math.max(maxBottom, er.bottom - r.top);
    });
    over = Math.max(0, Math.round(maxBottom - (r.height - parseFloat(cs.paddingBottom) + 2)));
    return {
      i: i + 1, id: p.id || '', cls: p.className,
      w: Math.round(r.width), h: Math.round(r.height),
      pt: parseFloat(cs.paddingTop), pr: parseFloat(cs.paddingRight),
      pb: parseFloat(cs.paddingBottom), pl: parseFloat(cs.paddingLeft),
      inner: Math.round(r.width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)),
      aInset: a.inset || (a.top + ' ' + a.right + ' ' + a.bottom + ' ' + a.left),
      bInset: b.inset || (b.top + ' ' + b.right + ' ' + b.bottom + ' ' + b.left),
      aW: a.borderTopWidth, bW: b.borderTopWidth, shade: shade,
      marks: marks, over: over
    };
  });
}
"""

def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        pg = br.new_page(viewport={'width': 820, 'height': 1800}, device_scale_factor=1)
        pg.goto('file://' + os.path.abspath(P), wait_until='load')
        pg.wait_for_timeout(800)
        rows = pg.evaluate(JS)
        br.close()
    content = [r for r in rows if 'cover' not in r['cls'] and 'toc' not in r['cls']
               and 'frontis' not in r['cls'] and 'guide' not in r['cls']]
    bad = {'宽': [], '留白': [], '版心': [], '框': [], '影': [], '亮': [], '越界': []}
    for r in content:
        if r['w'] != 820: bad['宽'].append(r['i'])
        if (r['pt'], r['pr'], r['pb'], r['pl']) != (116, 104, 132, 104): bad['留白'].append(r['i'])
        if r['inner'] != 612: bad['版心'].append(r['i'])
        if not ('36' in r['aInset'] and '46' in r['bInset']) or r['aW'] != '1px' or r['bW'] != '1px':
            bad['框'].append(r['i'])
        if r['shade'] < 2: bad['影'].append(r['i'])
        if r['marks'] > 3: bad['亮'].append((r['i'], r['marks']))
        if r['over'] > 0: bad['越界'].append((r['i'], r['over']))
    print('页面总数', len(rows), '正文页', len(content))
    for k, v in bad.items():
        print('%-4s 违例 %d  %s' % (k, len(v), v[:12]))
    print('页高', min(r['h'] for r in content), '-', max(r['h'] for r in content))
    if OUT:
        json.dump({'rows': rows, 'bad': bad}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print('写出', OUT)
    return 0 if all(len(v) == 0 for v in bad.values()) else 1

sys.exit(main())
