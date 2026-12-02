# -*- coding: utf-8 -*-
"""总装：从内容模块从零重建整本合册（CI 与本地共用）。

结构：封面（按课数、版本、年月生成）＋ 第 1–5 课原页（取自五课合览，不重排）
      ＋ 第 6 课起由 lessons_*.py 逐课渲染。

用法：
  python3 tools/build_book.py            只重建 docs/book.html 与合览，不覆盖单课页
  python3 tools/build_book.py --full     同时重出 docs/lesson06..N.html
  python3 tools/build_book.py --check    只在生成结果与现有 book.html 不一致时报错退出
"""
import base64
import copy
import glob
import hashlib
import importlib
import io
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B
import toc_plan as T
import style_v328

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
# 1–5 课原页源文件查找优先级：tools/base（主库保留）→ 仓库根 → 旧归档（历史回退，不报错）
_BASE_CANDIDATES = [
    os.path.join(ROOT, 'tools', 'base', '三字经·样书·五课合览.html'),
    os.path.join(ROOT, '三字经·样书·五课合览.html'),
    os.path.join(ROOT, '_archive', '旧样张与旧课数样书', '三字经·样书·五课合览.html'),
]
BASE = next((p for p in _BASE_CANDIDATES if os.path.exists(p)), _BASE_CANDIDATES[0])

PH_CSS = """
figure.ph .phbox{width:100%;aspect-ratio:4/3;border:1px dashed #D6C9AE;background:#FBF7EC;
  display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px}
figure.ph .phbox .k{font-family:"Noto Sans SC",sans-serif;font-size:11px;letter-spacing:.28em;color:#BCAF93}
.page.long .kid p{margin:0 0 10px;line-height:1.92;font-size:17.5px}
.page.long .kid .lead{margin-bottom:14px}
.page.long .kid figure{margin:10px 0}
figure.ph .phbox .f{font-family:"Noto Serif SC",serif;font-size:15px;color:#8C7F63;letter-spacing:.12em}
"""

TOC_CSS = """
.page.toc,.page.toc2{padding:64px 64px 54px}
.toc h1,.toc2 h1{font-size:34px;font-weight:600;letter-spacing:.28em;margin:0 0 10px}
.toc .tl,.toc2 .tl{font-family:"Noto Sans SC",sans-serif;font-size:12.5px;color:var(--muted);line-height:2;letter-spacing:.04em;margin-bottom:26px}
.toc .qbar{display:flex;align-items:center;gap:12px;margin:0 0 22px;flex-wrap:wrap}
.toc .qbar input{flex:1 1 300px;padding:11px 14px;border:1px solid var(--line);background:#FCF8EF;font-family:"Noto Serif SC",serif;font-size:16px;color:var(--ink);outline:none;min-width:0}
.toc .qbar input:focus{border-color:var(--ochre)}
.toc .qbar .hint{font-family:"Noto Sans SC",sans-serif;font-size:11.5px;color:var(--muted);white-space:nowrap;letter-spacing:.06em}
#hits{display:none;margin:0 0 24px;font-family:"Noto Sans SC",sans-serif;font-size:12.5px;line-height:1.9;color:var(--ink2)}
#hits a{display:block;padding:5px 0;border-bottom:1px dashed var(--line);color:var(--ink2);text-decoration:none}
#hits a:hover{color:var(--ochre)}
#hits .none{color:var(--muted)}
.toc .grp{margin-top:20px}
.toc .cls+.cls{margin-top:30px;padding-top:24px;border-top:1px solid var(--line)}
.toc .ch{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;margin-bottom:6px}
.toc .cn{font-size:21px;letter-spacing:.22em;color:var(--ink)}
.toc .cq{font-family:"Noto Sans SC",sans-serif;font-size:12px;letter-spacing:.14em;color:var(--ochre)}
.toc .cc{font-family:"Noto Sans SC",sans-serif;font-size:11.5px;color:var(--muted);letter-spacing:.06em;margin-left:auto}
.toc .gh{display:flex;align-items:baseline;gap:12px;border-bottom:1px solid var(--line);padding-bottom:8px}
.toc .gn{font-family:"Noto Sans SC",sans-serif;font-size:11.5px;letter-spacing:.24em;color:var(--ochre)}
.toc .gt{font-family:"Noto Sans SC",sans-serif;font-size:12px;color:var(--muted);letter-spacing:.06em}
.toc .cols{column-count:2;column-gap:38px;margin-top:8px}
.toc a.it{display:flex;align-items:baseline;padding:5px 0;font-size:14px;color:var(--ink);text-decoration:none;break-inside:avoid;line-height:1.7}
.toc a.it:hover .ln{color:var(--ochre)}
.toc .no{font-family:"Noto Sans SC",sans-serif;font-size:10.5px;color:var(--muted);flex:0 0 28px;letter-spacing:.04em}
.toc .ln{flex:0 1 auto}
.toc .dots{flex:1 1 12px;margin:0 6px;border-bottom:1px dotted #D9CDB4;transform:translateY(-3px)}
.toc .pg{font-family:"Noto Sans SC",sans-serif;font-size:11px;color:var(--muted);flex:0 0 28px;text-align:right}
.toc2 .cols{column-count:2;column-gap:36px;margin-top:8px}
.toc2 .it{display:flex;align-items:baseline;padding:5px 0;font-size:13.5px;color:#8C7F63;break-inside:avoid;line-height:1.7}
.toc2 .no{font-family:"Noto Sans SC",sans-serif;font-size:10.5px;color:#BCAF93;flex:0 0 28px}
.toc2 .tag{font-family:"Noto Sans SC",sans-serif;font-size:10px;color:#B7A88B;border:1px solid #E6DBC4;padding:0 4px;margin-left:auto;flex:0 0 auto;letter-spacing:.08em}
.toc .note2,.toc2 .note2{font-family:"Noto Sans SC",sans-serif;font-size:11.5px;color:var(--muted);line-height:2;margin-top:28px;border-top:1px solid var(--line);padding-top:14px}
.go-toc{position:fixed;right:16px;bottom:16px;z-index:9;display:flex;font-family:"Noto Sans SC",sans-serif;font-size:11.5px}
.go-toc a{padding:8px 11px;background:#FBF6E9;border:1px solid #E0D5BD;color:var(--ink2);text-decoration:none;letter-spacing:.14em;box-shadow:0 4px 14px rgba(60,45,30,.10)}
.go-toc a+a{border-left:0}
.go-toc a:hover{color:var(--ochre)}
@media(max-width:760px){.toc,.toc2{padding:40px 22px 34px}.toc .cols,.toc2 .cols{column-count:1}.go-toc{right:8px;bottom:8px}}
"""

CLASS_CSS = """
.page.guide{padding:64px 64px 54px}
.guide h1{font-size:34px;font-weight:600;letter-spacing:.28em;margin:0 0 12px}
.guide .tl{font-family:"Noto Sans SC",sans-serif;font-size:12.5px;color:var(--muted);line-height:2;letter-spacing:.04em;margin-bottom:30px}
.guide .gc{padding:4px 0 4px 18px;margin-bottom:26px;border-left:3px solid var(--ochre)}
.guide .g1{border-left-color:#A2503B}
.guide .g2{border-left-color:#6F8A86}
.guide .g3{border-left-color:#7C9068}
.guide .gh2{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}
.guide .nm{font-size:23px;letter-spacing:.26em;color:var(--ink)}
.guide .rq{font-family:"Noto Sans SC",sans-serif;font-size:12px;letter-spacing:.12em;color:var(--ink2)}
.guide .rq em{font-style:normal;color:var(--ochre)}
.guide .gd{font-size:15px;line-height:2.1;margin-top:10px;color:var(--ink)}
.guide .gd b{font-weight:600}
.guide .gs{font-family:"Noto Sans SC",sans-serif;font-size:11.5px;color:var(--muted);line-height:2;margin-top:10px;letter-spacing:.04em}
.guide .gn2{font-size:13.5px;line-height:2;margin-top:9px;color:var(--ink2);opacity:.82}
.guide .note2{font-family:"Noto Sans SC",sans-serif;font-size:11.5px;color:var(--muted);line-height:2;margin-top:30px;border-top:1px solid var(--line);padding-top:14px}
@media(max-width:760px){.guide{padding:40px 22px 34px}.guide .nm{font-size:19px}.guide .gd{font-size:14.5px}}
"""

SEARCH_JS = r"""
<script>
(function(){
  var q=document.getElementById('q'),hits=document.getElementById('hits'),idx=null;
  if(!q||!hits)return;
  function esc(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
  function build(){
    idx=[];
    var ps=document.querySelectorAll('.page[id^="k"]');
    for(var i=0;i<ps.length;i++){
      var p=ps[i],n=parseInt(p.id.slice(1),10),t=p.textContent.replace(/\s+/g,' ');
      var nx=p.nextElementSibling;
      if(nx&&nx.classList&&nx.classList.contains('adult')) t+=' '+nx.textContent.replace(/\s+/g,' ');
      idx.push({n:n,t:t,href:'#k'+p.id.slice(1),next:0});
    }
    var nxt=document.querySelectorAll('.toc2 .it');
    for(var j=0;j<nxt.length;j++){
      var it=nxt[j],no=it.querySelector('.no');
      if(!no)continue;
      idx.push({n:parseInt(no.textContent,10),t:it.textContent.replace('待写','').replace(/\s+/g,' '),
                href:'#toc2',next:1});
    }
    idx.sort(function(a,b){return a.n-b.n;});
  }
  function run(){
    var v=q.value.trim();
    if(!v){hits.style.display='none';hits.innerHTML='';return;}
    if(!idx)build();
    var out=[],k;
    for(k=0;k<idx.length&&out.length<16;k++){
      if(idx[k].t.indexOf(v)>-1){
        var pos=idx[k].t.indexOf(v);
        var sn=idx[k].t.slice(Math.max(0,pos-16),pos+v.length+34);
        var lab=idx[k].next?('续 '+idx[k].n+' 课·待写'):('第 '+idx[k].n+' 课');
        var tail=idx[k].next?'　（续编存目）':'';
        out.push('<a href="'+idx[k].href+'">'+lab+'　…'+esc(sn)+'…'+tail+'</a>');
      }
    }
    hits.style.display='block';
    hits.innerHTML=out.length?out.join(''):'<div class="none">没有找到。换个词，或只搜两个字。</div>';
  }
  q.addEventListener('input',run);
  q.addEventListener('keydown',function(e){
    if(e.key==='Enter'){var a=hits.querySelector('a');if(a){location.hash=a.getAttribute('href');}}
  });
})();
</script>
"""

NAV_CSS = """
.page.land{outline:2px solid rgba(162,80,59,.45);outline-offset:1px}
"""

NAV_JS = r"""
<script>
(function(){
  var seq=0;
  function go(id){
    var t=document.getElementById(id);
    if(!t)return;
    var my=++seq, n=0;
    (function step(){
      if(my!==seq)return;
      t.scrollIntoView({block:'start'});
      if(n++>10)return;
      setTimeout(step,160);
    })();
    t.classList.add('land');
    setTimeout(function(){t.classList.remove('land');},1500);
  }
  document.addEventListener('click',function(e){
    var a=e.target.closest?e.target.closest('a[href^="#"]'):null;
    if(!a)return;
    var id=a.getAttribute('href').slice(1);
    if(!id||!document.getElementById(id))return;
    e.preventDefault();
    go(id);
    if(history.replaceState)history.replaceState(null,'','#'+id);
  },false);
  if(location.hash&&location.hash.length>1){
    var id0=location.hash.slice(1);
    if(document.getElementById(id0))setTimeout(function(){go(id0);},60);
  }
})();
</script>
"""
CN = '〇一二三四五六七八九'


def cn_num(n):
    """1–999 的口语式汉字数字：十一、八十六、一百一十一。"""
    if n < 10:
        return CN[n]
    if n < 20:
        return '十' + (CN[n % 10] if n % 10 else '')
    if n < 100:
        return CN[n // 10] + '十' + (CN[n % 10] if n % 10 else '')
    h, r = divmod(n, 100)
    head = CN[h] + '百'
    if not r:
        return head
    if r < 10:
        return head + '零' + CN[r]
    if r < 20:
        return head + '一' + cn_num(r)
    return head + cn_num(r)


def load_lessons():
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'tools', 'lessons_*.py'))):
        name = os.path.splitext(os.path.basename(path))[0]
        # 深拷贝：patch_201 会就地改课次，同一进程第二次加载会整体错位
        out.extend(copy.deepcopy(importlib.import_module(name).LESSONS))
    import polish_71_86 as PL
    out = [PL.polish(d) if 71 <= int(d['n']) <= 86 else d for d in out]
    # v3.2 校勘重排：删 27/28/135、并入 26、替 26/80/136、补 18 课 → 全书 201 课
    import patch_201 as P2
    out = P2.apply(out)
    out = sorted(out, key=lambda d: int(d['n']))
    # 统一按书内课次显示：早期模块存的是合稿编号（第103课起），页眉、页脚会与目录错位
    for d in out:
        n = int(d['n'])
        cn = cn_num(n)
        d['no_short'] = '第%s课' % cn
        d['no_cn'] = ' '.join(list('第%s课' % cn))
        for k in ('line', 'line_plain', 'h2'):
            d[k] = d[k].rstrip('。').strip()
        if ' · ' in d.get('runhead', ''):
            d['runhead'] = d['no_short'] + d['runhead'][d['runhead'].index(' · '):]
    return out


def meta_from_changelog():
    text = open(os.path.join(ROOT, 'CHANGELOG.md'), encoding='utf-8').read()
    m = re.search(r'##\s*(?:安装包\s*)?v(\d+\.\d+(?:\.\d+)?)\s*(?:—|·)\s*(\d{4})-(\d{2})-(\d{2})', text)
    if not m:
        return 'v0.0', '二〇二六年十一月'
    ver, y, mo, _d = m.groups()
    ym = {1: '一', 2: '二', 3: '三', 4: '四', 5: '五', 6: '六', 7: '七', 8: '八', 9: '九', 10: '十', 11: '十一', 12: '十二'}
    return 'v' + ver, ''.join(CN[int(c)] for c in y) + '年' + ym[int(mo)] + '月'



CV_CSS = """
.page.cover{position:relative;min-height:700px;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:70px 60px;background:radial-gradient(circle at 50% 38%,#FCF8EF 0%,#F8F3E6 60%,#F1E8D6 100%)}
.page.cover .frame{position:absolute;inset:24px;border:1px solid #E0D5BD;pointer-events:none}
.page.cover .frame:after{content:"";position:absolute;inset:6px;border:1px solid rgba(162,80,59,.32)}
.page.cover .cv-brand{font-family:"Noto Sans SC",sans-serif;font-size:11.5px;letter-spacing:.42em;color:#8A8074}
.page.cover .cv-main{display:flex;align-items:center;gap:54px;margin:36px 0 26px}
.page.cover .cv-gatha{display:flex;flex-direction:column;align-items:center;font-size:17px;color:#6F6A5F;flex:none}
.page.cover .cv-gatha .c{line-height:1.95}
.page.cover .cv-gatha .sp{height:1.1em}
.page.cover .cv-title{display:flex;flex-direction:column;align-items:center;font-size:62px;line-height:1.12;color:#2F2A24;flex:none}
.page.cover .cv-title .c{font-weight:600}
.page.cover .cv-seal{position:absolute;right:76px;bottom:74px;width:46px;height:46px;background:#A2503B;color:#FBF6E9;font-size:20px;line-height:46px;text-align:center;border-radius:3px;box-shadow:inset 0 0 0 3px rgba(251,246,233,.5);margin-left:6px}
.page.cover .cv-sub{font-size:14.5px;letter-spacing:.26em;color:#7B6E5C}
.page.cover .cv-rule{width:176px;border-top:1px solid #D8CCB4;margin:26px 0 20px}
.page.cover .cv-base{font-family:"Noto Sans SC",sans-serif;font-size:11.5px;line-height:2.1;letter-spacing:.1em;color:#8A8074;text-align:center}
.page.cover .cv-base b{font-weight:500;color:#6B6152;letter-spacing:.14em}
.page.cover .cv-base .kv{display:inline-block;white-space:nowrap;margin:0 14px}
.page.frontis{padding:92px 64px;min-height:640px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.fr-series{font-family:"Noto Sans SC",sans-serif;font-size:11.5px;letter-spacing:.34em;color:#8A8074}
.fr-title{font-size:50px;letter-spacing:.3em;margin:28px 0 10px;color:#2F2A24;font-weight:600}
.fr-sub{font-size:13.5px;letter-spacing:.2em;color:#7C6E5C}
.fr-rule{width:210px;border-top:1px solid #DCD0B8;margin:30px 0 22px}
.fr-author{font-size:15.5px;letter-spacing:.34em;color:#3B352F}
.fr-meta{font-family:"Noto Sans SC",sans-serif;font-size:12.5px;line-height:2.35;letter-spacing:.08em;color:#8A8074;margin-top:26px;max-width:600px}
.fr-meta span{display:block}
.fr-meta b{font-weight:500;color:#6B6152;letter-spacing:.14em}
.fr-meta .mb{display:none}
.fr-seal{margin-top:30px;width:50px;height:50px;border:1px solid #A2503B;color:#A2503B;font-size:20px;line-height:50px;border-radius:3px}
@media(max-width:640px){
 .page.cover{padding:46px 22px;min-height:560px}
 .page.cover .cv-gatha{display:none}
 .page.cover .cv-main{gap:0;margin:26px 0 18px}
 .page.cover .cv-title{flex-direction:row;font-size:38px;gap:.08em}
 .page.cover .cv-title .c{letter-spacing:.06em}
 .page.cover .cv-main{flex-direction:column;gap:14px;justify-content:center}
 .page.cover .cv-seal{position:static;margin:0}
 .page.cover .cv-base .kv{display:block;margin:3px 0}
 .page.cover .cv-base{font-size:12.5px}
 .fr-title{font-size:34px;letter-spacing:.24em}
 .fr-meta{font-size:13.5px;max-width:100%}
 .fr-meta .mb{display:block}
 .page.frontis{padding:56px 26px;min-height:520px}
}
"""

def V(t):
    return ''.join('<span class="c">%s</span>' % ch for ch in t)


def cover_for(lessons):
    ver, ym = meta_from_changelog()
    n = len(lessons) + 6
    return ('<div class="page cover" id="cover">\n'
            '  <div class="frame"></div>\n'
            '  <div class="cv-brand">润 泽 说 · 少 儿 启 蒙 国 学</div>\n'
            '  <div class="cv-main">\n'
            '    <div class="cv-gatha">%s</div>\n'
            '    <div class="cv-title">%s</div>\n'
            '    <div class="cv-gatha">%s</div>\n'
            '    <div class="cv-seal">蒙</div>\n'
            '  </div>\n'
            '  <div class="cv-sub">一句一故事　一图一世界</div>\n'
            '  <div class="cv-rule"></div>\n'
            '  <div class="cv-base"><span class="kv"><b>底本</b>　通行增补本</span><span class="kv"><b>体例</b>　二百零一课，一课两页</span><span class="kv"><b>读者</b>　亲子共读 4–9 岁</span><span class="kv">%s　·　%s</span></div>\n'
            '</div>' % (V('教之道') + '<i class="sp"></i>' + V('贵以专'),
                        V('三字经'), V('人之初') + '<i class="sp"></i>' + V('性本善'), ver, ym))


def frontis_for(lessons):
    ver, ym = meta_from_changelog()
    return ('<div class="page frontis" id="frontis">\n'
            '  <div class="fr-series">润 泽 说 　道 可 道 · 少 儿 启 蒙 国 学</div>\n'
            '  <div class="fr-title">三 字 经</div>\n'
            '  <div class="fr-sub">一句一故事　一图一世界</div>\n'
            '  <div class="fr-rule"></div>\n'
            '  <div class="fr-author">润 泽　著</div>\n'
            '  <div class="fr-meta">'
            '<span><b>底本</b>　通行增补本，补十八、复三、并二、删一，<br class="mb">成二百零一课</span>'
            '<span><b>体例</b>　一课两页：少儿读本（田字格 · 共读）／<br class="mb">成人研学（考辨 · 存疑）</span>'
            '<span><b>参证</b>　三才五蕴太极空杯模型 · 金刚般若范式 ·<br class="mb">老庄与历代注疏</span>'
            '<span><b>版本</b>　%s　·　%s</span>'
            '</div>\n'
            '  <div class="fr-seal">蒙</div>\n'
            '</div>' % (ver, ym))


def toc_entries(lessons):
    """已成课次：课号、原句、页码（少儿页）。"""
    lines = {}
    for d in lessons:
        lines[int(d['n'])] = d['line_plain']
    lines.update(T.LINES_1_5)
    return [(n, lines[n], 2 * n) for n in sorted(lines)]


def _toc_group(no, name, a, b, by_n):
    items = []
    for n in range(a, b + 1):
        line, folio = by_n[n]
        items.append('      <a class="it" href="#k%d"><span class="no">%d</span>'
                     '<span class="ln">%s</span><span class="dots"></span>'
                     '<span class="pg">%d</span></a>' % (n, n, line, folio))
    return ('    <div class="grp">\n      <div class="gh"><span class="gn">%s</span>'
            '<span class="gt">%s　第 %d–%d 课</span></div>\n'
            '      <div class="cols">\n%s\n      </div>\n    </div>'
            % (no, name, a, b, '\n'.join(items)))


def toc_page(lessons):
    rows = toc_entries(lessons)
    by_n = {n: (line, folio) for (n, line, folio) in rows}
    blocks = []
    for (cname, ckey, a, b) in T.CLASSES:
        inner = [_toc_group(no, name, ga, gb, by_n) for (no, name, ga, gb) in T.GROUPS
                 if a <= ga and gb <= b]
        blocks.append('  <div class="cls">\n'
                      '    <div class="ch"><span class="cn">%s</span><span class="cq">%s</span>'
                      '<span class="cc">第 %d–%d 课 · %d 课</span></div>\n%s\n  </div>'
                      % (cname, ckey, a, b, b - a + 1, '\n'.join(inner)))
    return ('<div class="page toc" id="toc">\n'
            '  <div class="runhead"><span>润泽少儿启蒙国学 · 三字经</span><span class="c">目 录</span></div>\n'
            '  <h1>目 录</h1>\n'
            '  <div class="tl">%s课，一课两页。点课号到该课少儿页，成人页在后一页；题下数字为该课少儿页页码。'
            '三段分作三大类：立人、知世、劝学；每一类下的小节，是读法上的细目。</div>\n'
            '  <div class="qbar"><input id="q" type="search" autocomplete="off" '
            'placeholder="搜原文、字词、人名、典名（全书二百零一课）　如：中庸／断机杼／项橐" aria-label="查册">'
            '<span class="hint">回车到第一处</span></div>\n'
            '  <div id="hits"></div>\n'
            '%s\n'
            '  <div class="note2">%s</div>\n'
            '</div>' % (cn_num(int(lessons[-1]['n'])), '\n'.join(blocks),
            ('分段只是读法上的分段，课次照旧一贯到底。续编（第%s课起）另页存目，尚未成课。' % cn_num(T.NEXT_START))
            if T.NEXT else '分段只是读法上的分段，课次照旧一贯到底。全书三类：立人（1–78）、知世（79–154）、'
                           '劝学（155–201）；十二段为其下细目，末课为「戒之哉，宜勉力」。'))


GUIDE = [
    ('g1', '立人', '何以为人', 1, 78,
     '从「人之初，性本善」起，先把一个人立住：先孝悌，次见闻，再数文名物、伦常十义，一层一层铺上去。'
     '到「此十义，人所同」，人的底子算是打好了。',
     '数文名物一段不是闲笔——天地、四时、五行、六谷、六畜、七情、八音、九族、十义一一数过，'
     '是让孩子先知道自己在天地人群里站在哪儿。'),
    ('g2', '知世', '何以知世', 79, 154,
     '从「凡训蒙，须讲究」起，先立治学次第、再列四书六经，然后一部一部史书读下来：上古世系、周室东迁、'
     '秦汉六朝、隋唐五代、宋元明清，末了六课（第 149–154 课）讲读史之法——古今史全在兹，史虽繁读有次，'
     '到「通古今，若亲目」，世道的来路算是看清了。',
     '这一段最容易被读成「背朝代」。其实要紧的不是记住谁在哪年，而是看清治乱为何交替、'
     '同一套制度为何有时养人、有时伤人。'),
    ('g3', '劝学', '如何成人', 155, 201,
     '从「口而诵，心而惟」起，四十七课全是人的实例：仲尼师项橐、赵普读鲁论、囊萤映雪、刘晏七岁、'
     '梁灏八十二。到「戒之哉，宜勉力」，把前面一百五十四课的理，收到自己身上。',
     '这四十七课占全书四分之一，是全书最重的落点：道理都讲完了，最后问的是——你肯不肯走。'),
]


def guide_page(lessons):
    rows = []
    for (cls, name, key, a, b, gd, note) in GUIDE:
        segs = ['%s %d–%d' % (gn, ga, gb) for (no, gn, ga, gb) in T.GROUPS if a <= ga and gb <= b]
        rows.append('  <div class="gc %s">\n'
                    '    <div class="gh2"><span class="nm">%s</span><span class="rq"><em>%s</em>'
                    '　第 %d–%d 课 · %d 课</span></div>\n'
                    '    <div class="gd">%s</div>\n'
                    '    <div class="gn2">%s</div>\n'
                    '    <div class="gs">%s</div>\n'
                    '  </div>' % (cls, name, key, a, b, b - a + 1, gd, note, '　'.join(segs)))
    return ('<div class="page guide" id="guide">\n'
            '  <div class="runhead"><span>润泽少儿启蒙国学 · 三字经</span><span class="c">三 类 读 法</span></div>\n'
            '  <h1>三 类 读 法</h1>\n'
            '  <div class="tl">全书二百零一课，按「读法」分三类，不按篇幅平分：立人七十八课，知世七十六课，劝学四十七课。'
            '三类不是三种内容，是三重任务——先把人立住，再把世看清，最后自己肯走。</div>\n'
            '%s\n'
            '  <div class="note2">十二段仍作目录级细目，照着原文次序走；五类（启蒙立身／名物常识／伦常日用／经史世系／勤学劝勉）'
            '只作编稿内部查用，不入正式目录。三类与十二段并不冲突：类是骨架，段是关节。</div>\n'
            '</div>' % '\n'.join(rows))


def toc_page_next():
    if not T.NEXT:
        return ''
    rows = []
    for i, line in enumerate(T.NEXT):
        n = T.NEXT_START + i
        rows.append((n, line))
    grp = []
    for (no, name, a, b) in T.NEXT_GROUPS:
        items = ['      <div class="it"><span class="no">%d</span><span class="ln">%s</span>'
                 '<span class="tag">待写</span></div>' % (n, line)
                 for (n, line) in rows if a <= n <= b]
        grp.append('    <div class="grp">\n      <div class="gh"><span class="gn">%s</span>'
                   '<span class="gt">%s　第 %d–%d 课</span></div>\n'
                   '      <div class="cols">\n%s\n      </div>\n    </div>'
                   % (no, name, a, b, '\n'.join(items)))
    return ('<div class="page toc2" id="toc2">\n'
            '  <div class="runhead"><span>润泽少儿启蒙国学 · 三字经</span><span class="c">续 编 存 目</span></div>\n'
            '  <h1>续 编 存 目</h1>\n'
            '  <div class="tl">「考世系，知终始」之后，三字经还有读史与勤学两大段。尚未成课的部分，按通行本一句一课占位排号，留出位置；成课时以校定底本为定，课次可整体重排。</div>\n'
            '%s\n'
            '  <div class="note2">存目句依通行本录，未校异文；课次为占位，不作准。</div>\n'
            '</div>' % '\n'.join(grp))




NAV_A = 'style="color:#A2503B;text-decoration:none"'
NAV_OPEN = ('<!--seo:nav--><nav style="max-width:760px;margin:48px auto 0;'
            'padding:18px 28px 40px;border-top:1px solid rgba(0,0,0,.12);display:flex;'
            'flex-wrap:wrap;gap:12px 24px;justify-content:space-between;font-size:13px;'
            'font-family:Noto Sans SC,sans-serif;color:#7B6E5C">')
NAV_CLOSE = '</nav><!--/seo:nav-->'
# 第 1–5 课的单课页不在此列，第 6 课的上一课需单独给
FIVE = ('05', '昔孟母，择邻处。子不学，断机杼。')


def nav_lesson(lessons, i, total):
    """单课页底部的「上一课／下一课」导航，由课次自动排。"""
    d = lessons[i]
    n = int(d['n'])
    items = ['<a href="index.html" %s>三字经·%d 课总目录</a>' % (NAV_A, total)]
    if i > 0:
        pv = lessons[i - 1]
    elif n == 6:
        pv = {'n': FIVE[0], 'line': FIVE[1]}
    else:
        pv = None
    if pv:
        items.append('<a href="lesson%02d.html" %s>← 第 %d 课 %s</a>'
                     % (int(pv['n']), NAV_A, int(pv['n']), pv['line']))
    if i + 1 < len(lessons):
        nx = lessons[i + 1]
        items.append('<a href="lesson%02d.html" %s>第 %d 课 %s →</a>'
                     % (int(nx['n']), NAV_A, int(nx['n']), nx['line']))
    items.append('<a href="appendix.html" %s>附录：次第链条</a>' % NAV_A)
    items.append('<a href="apk.html" %s>安卓 APK 下载</a>' % NAV_A)
    return NAV_OPEN + ''.join(items) + NAV_CLOSE


BASE_URL = 'https://q1z2q3-debug.github.io/daokedao-sanzijing'
OG_IMAGE = BASE_URL + '/og.png'


def _esc(t):
    return t.replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;')


def seo_lesson(d):
    """单课页 SEO 头：由课号与本句生成，不手写。"""
    n = int(d['n'])
    url = '%s/lesson%02d.html' % (BASE_URL, n)
    line = d['line_plain']
    title = '三字经·第 %d 课 %s｜润泽说' % (n, line)
    desc = ('《三字经》第 %d 课「%s」：田字格与字源、少儿共读、'
            '成人研学·古今汇观，附配图与课前次第。' % (n, line))
    ld = ('{"@context":"https://schema.org","@type":"LearningResource",'
          '"name":"%s","description":"%s","url":"%s","inLanguage":"zh-Hans",'
          '"learningResourceType":"读本一课","educationalLevel":"小学低年级",'
          '"isPartOf":{"@type":"Book","@id":"%s/book.html#book",'
          '"name":"润泽说 少儿启蒙国学读本《三字经》"},'
          '"author":{"@type":"Person","name":"润泽"},'
          '"breadcrumb":{"@type":"BreadcrumbList","itemListElement":['
          '{"@type":"ListItem","position":1,"name":"三字经·201 课","item":"%s/"},'
          '{"@type":"ListItem","position":2,"name":"第 %d 课 %s","item":"%s"}]}}'
          % (_esc(title), _esc(desc), url, BASE_URL, BASE_URL, n, _esc(line), url))
    return title, ('<!-- seo:begin -->\n'
                   '<meta name="description" content="%s">\n'
                   '<meta name="robots" content="index,follow,max-image-preview:large">\n'
                   '<link rel="canonical" href="%s">\n'
                   '<meta property="og:type" content="article">\n'
                   '<meta property="og:site_name" content="润泽说 道可道">\n'
                   '<meta property="og:title" content="%s">\n'
                   '<meta property="og:description" content="%s">\n'
                   '<meta property="og:url" content="%s">\n'
                   '<meta property="og:image" content="%s">\n'
                   '<meta name="twitter:card" content="summary_large_image">\n'
                   '<meta name="twitter:title" content="%s">\n'
                   '<meta name="twitter:description" content="%s">\n'
                   '<meta name="twitter:image" content="%s">\n'
                   '<meta name="author" content="润泽">\n'
                   '<script type="application/ld+json">%s</script>\n'
                   '<!-- seo:end -->\n'
                   % (_esc(desc), url, _esc(title), _esc(desc), url, OG_IMAGE,
                      _esc(title), _esc(desc), OG_IMAGE, ld))


def apply_seo(page, title, seo):
    """把标题与 SEO 段放进装配器生成的 head（顺序同历代单课页：seo 段 → title → viewport）。"""
    page = re.sub(r'<title>.*?</title>\n', '', page, count=1)
    return page.replace('<meta charset="utf-8">\n',
                        '<meta charset="utf-8">\n\n\n\n\n%s<title>%s</title>\n'
                        % (seo, title), 1)

SEO_RE = re.compile(r'<!-- seo:begin -->.*?<!-- seo:end -->\n', re.S)


def carry_head(html, prev_path):
    """沿用旧站点的 SEO 头与站点标题。

    这段由发布环节手工写入 docs/book.html，不在装配器内；重建时若直接覆盖，
    线上 SEO 与 og 卡片会整段消失。以现有成品为准搬过来，--check 才可能通过。
    """
    if not os.path.exists(prev_path):
        return html
    prev = open(prev_path, encoding='utf-8').read()
    t = re.search(r'<title>(.*?)</title>', prev, re.S)
    if t:
        html = re.sub(r'<title>.*?</title>', '<title>%s</title>' % t.group(1), html, count=1)
    m = SEO_RE.search(prev)
    if m:
        html = html.replace('<meta charset="utf-8">\n',
                            '<meta charset="utf-8">\n\n\n\n%s' % m.group(0), 1)
    return html


def head_pages(count=5):
    """取第 1–5 课原页（不重排）。

    以 `<div class="lesson-no">` 定位每课页首，向前回退到所在 page 的开标签；
    封面、目录页不含 lesson-no，故不会被误取。源优先五课合览（原页定稿）。
    """
    src = BASE if os.path.exists(BASE) else os.path.join(DOCS, 'book.html')
    text = open(src, encoding='utf-8').read()
    marks = [m.start() for m in re.finditer(r'<div class="lesson-no">', text)]
    if len(marks) < count:
        raise SystemExit('五课合览中课页不足 %d 个' % count)
    starts = []
    for mk in marks[:count]:
        a = text.rfind('<div class="page', 0, mk)
        starts.append(a)
    starts.append(marks[count] if len(marks) > count else text.rindex('</body>'))
    blocks = []
    for a, b in zip(starts[:count], starts[1:]):
        block = text[a:b].rstrip()
        while block.endswith('-->'):
            block = block[:block.rindex('<!--')].rstrip()
        block = re.sub(r'<div class="page[^>]*>', '<div class="page">', block, count=1)
        blocks.append(block)
    return '\n'.join(blocks)


ASSET_DIR = os.path.join(DOCS, 'assets')


def externalize(html, prefix='assets/'):
    """把 base64 图落成 docs/assets/ 的共用 WebP，正文改相对路径。

    文件名取内容哈希，同一张图在不同课页、合册、单课页只存一份；
    保持原像素尺寸，quality=82、method=6。
    """
    os.makedirs(ASSET_DIR, exist_ok=True)
    used = set()
    # 头五课取自旧 book.html，可能已是相对路径：先归一前缀，并把它们算作在用
    html = re.sub(r'src="(?:docs/)?assets/', 'src="%s' % prefix, html)
    used |= set(re.findall(r'src="%s([^"]+)"' % re.escape(prefix), html))

    def rep(m):
        data = m.group(1)
        raw = base64.b64decode(data)
        name = 'p%s.webp' % hashlib.md5(raw).hexdigest()[:12]
        path = os.path.join(ASSET_DIR, name)
        if not os.path.exists(path):
            im = Image.open(io.BytesIO(raw)).convert('RGB')
            im.save(path, 'WEBP', quality=82, method=6)
        used.add(name)
        return 'src="%s%s"' % (prefix, name)

    out = re.sub(r'src="data:image/jpeg;base64,([A-Za-z0-9+/=]+)"', rep, html)
    return out, used


def prune_assets(used):
    for name in os.listdir(ASSET_DIR):
        if name.endswith('.webp') and name not in used:
            os.remove(os.path.join(ASSET_DIR, name))


def render_pages(lessons):
    pages = {}
    for d in lessons:
        folio = 2 * int(d['n'])
        pages[d['n']] = (B.mark_page(style_v328.tidy(B.kid_plain.apply(B.kid_page(d, folio))), d, 'kid')
                         + B.mark_page(B.adult_page(d, folio + 1), d, 'adult'))
    return pages


def assemble(lessons, css):
    head = head_pages()
    pages = render_pages(lessons)
    parts = [cover_for(lessons), frontis_for(lessons), toc_page(lessons), guide_page(lessons), toc_page_next(), head]
    body = '\n'.join(p for p in parts if p) + ''.join(
        '\n\n<!-- 第 %s 课 -->\n%s' % (d['n'], pages[d['n']]) for d in lessons)
    body = re.sub(r'\n{3,}(?=<!-- 第 \d+ 课 -->)', '\n\n', body)
    # 给每一课少儿页挂锚点 k1..kN（封面与目录页类名不同，不入此列）
    cnt = {'i': 0}

    def _anch(m):
        cnt['i'] += 1
        return '<div class="page" id="k%d">' % cnt['i']

    body = re.sub(r'<div class="page(?: long)?">', _anch, body)
    body += ('\n<div class="go-toc"><a href="#toc">目 录</a>%s<a href="#k%d">末 课</a></div>\n'
             % ('<a href="#toc2">续 编</a>' if T.NEXT else '', int(lessons[-1]['n'])) + SEARCH_JS + NAV_JS)
    return B.head('三字经·%s课合览（样书 %s）' % (cn_num(len(lessons) + 5), meta_from_changelog()[0]), '三', css) + body + B.TAIL


def main():
    lessons = load_lessons()
    v11 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            'lesson-v1.1.css'), encoding='utf-8').read()
    css = B.read_css() + CV_CSS + PH_CSS + TOC_CSS + NAV_CSS + '\n/* ==== SPEC v1.1 ==== */\n' + v11
    html = assemble(lessons, css)
    n = len(lessons)
    total = n + 6
    name = '三字经·样书·%s课合览.html' % cn_num(n + 5)
    out_book = os.path.join(ROOT, name)
    docs_book = os.path.join(DOCS, 'book.html')
    html = carry_head(html, docs_book)

    # 站点轻册：图落 docs/assets/，正文只写相对路径
    light, used = externalize(html, 'assets/')
    # 根目录合览：同一份内容，图片指到 docs/assets/，本地双击也能看图
    twin, _ = externalize(html, 'docs/assets/')
    prune_assets(used)

    if '--check' in sys.argv:
        cur = open(docs_book, encoding='utf-8').read() if os.path.exists(docs_book) else ''
        if cur == light:
            print('OK 总装结果与 docs/book.html 一致（%d 课，正文 %.2f MB，图 %d 张）'
                  % (total, len(light.encode()) / 1048576, len(used)))
            return 0
        print('DIFF 总装结果与 docs/book.html 不一致（新 %d 字节 / 旧 %d 字节）'
              % (len(light.encode()), len(cur.encode())))
        return 1

    open(out_book, 'w', encoding='utf-8').write(twin)
    open(docs_book, 'w', encoding='utf-8').write(light)
    print('%-46s %8.1f MB（图外置 %d 张）'
          % (os.path.relpath(out_book, ROOT), os.path.getsize(out_book) / 1048576, len(used)))

    # 单文件离线版：base64 全内嵌，供转发，不进仓
    offline = os.path.join(ROOT, '三字经·样书·%s课合览（单文件）.html' % cn_num(n + 5))
    open(offline, 'w', encoding='utf-8').write(html)
    print('%-46s %8.1f MB（离线转发用）'
          % (os.path.relpath(offline, ROOT), os.path.getsize(offline) / 1048576))

    if '--full' in sys.argv:
        all_used = set(used)
        for d in lessons:
            p = os.path.join(DOCS, 'lesson%02d.html' % int(d['n']))
            title, seo = seo_lesson(d)
            page = (B.head(title, d['fav'], css)
                    + B.mark_page(style_v328.tidy(B.kid_plain.apply(B.kid_page(d, 2 * int(d['n'])))), d, 'kid') + '\n'
                    + B.mark_page(B.adult_page(d, 2 * int(d['n']) + 1), d, 'adult') + B.TAIL)
            page = apply_seo(page, title, seo)
            page = page.replace(B.TAIL, '\n</div>\n\n' + nav_lesson(lessons, lessons.index(d), n + 5)
                                + '\n\n</body>\n</html>\n', 1)
            page, u = externalize(page, 'assets/')
            all_used |= u
            open(p, 'w', encoding='utf-8').write(page)
        prune_assets(all_used)
        print('单课页已重出：lesson%02d–lesson%02d' % (int(lessons[0]['n']), int(lessons[-1]['n'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
