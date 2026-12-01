# -*- coding: utf-8 -*-
"""echo_near —— 「呼应」只就近，不攀旧（渲染层，幂等）

问题：第 4 节末尾常有三到四句「呼应『某某』」，引的多是全书各处的旧句，
到中后段变成固定三联（本乎数／玉不琢／教之道），与本课无关，读来是套模板。

做法：
  1. 所引经文出自本课或前三课者，算真呼应，原样保留（每课最多一句）；
  2. 其余一律摘掉「呼应『X』」的壳，把话本身并成一段，题为「余义」——
     内容不丢，攀附不再；
  3. 一句真呼应也没有，就只留余义段，不凑三联。
"""
import glob
import importlib
import os
import re

HEAD = {1: '人之初，性本善', 2: '性相近，习相远', 3: '苟不教，性乃迁',
        4: '教之道，贵以专', 5: '昔孟母，择邻处'}

_P_ECHO = re.compile(r'<p\b[^>]*>呼应[^“”「」<>]{0,10}?[“「]([^”」]+)[”」][：:](.*?)</p>', re.S)


def verses():
    out = dict(HEAD)
    for path in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lessons_*.py'))):
        name = os.path.splitext(os.path.basename(path))[0]
        try:
            mod = importlib.import_module(name)
        except Exception:
            continue
        for d in getattr(mod, 'LESSONS', []):
            try:
                out[int(d['n'])] = d.get('line') or d.get('line_plain') or ''
            except Exception:
                pass
    return out


_CACHE = None


def _vmap():
    global _CACHE
    if _CACHE is None:
        _CACHE = verses()
    return _CACHE


def _norm(s):
    return re.sub(r'[，。、；：\s]', '', s or '')


_SEC = re.compile(r'(<section class="sect">.*?</section>)', re.S)
_YY = re.compile(r'<p>余义：.*?</p>', re.S)


def _one(seg, near):
    ms = list(_P_ECHO.finditer(seg))
    if not ms:
        return seg
    keep, best = None, None
    for m in ms:
        dist = near.get(_norm(m.group(1)))
        if dist is not None and (best is None or dist < best):
            best, keep = dist, m
    merged, first_merge = [], None
    for m in ms:
        if m is keep:
            continue
        body = m.group(2).strip().rstrip('；;，,。. ')
        if body:
            merged.append(body)
        if first_merge is None:
            first_merge = m
    pieces, pos = [], 0
    for m in ms:
        if m is keep:
            pieces.append(seg[pos:m.end()])
            pos = m.end()
            continue
        pieces.append(seg[pos:m.start()])
        if m is first_merge and merged:
            pieces.append('<p>余义：' + '；'.join(merged) + '。</p>')
        pos = m.end()
    pieces.append(seg[pos:])
    return ''.join(pieces)


def apply(html, n):
    n = int(n)
    vm = _vmap()
    near = {}
    for k in (n, n - 1, n - 2, n - 3):
        v = vm.get(k)
        if v:
            near[_norm(v)] = n - k
    if not _P_ECHO.search(html):
        return html
    parts = _SEC.split(html)
    out = []
    seen = set()
    for part in parts:
        if part.startswith('<section class="sect">'):
            part = _one(part, near)
            for m in _YY.finditer(part):
                key = _norm(re.sub('<[^>]+>', '', m.group(0)))
                if key in seen:
                    part = part[:m.start()] + part[m.end():]
                else:
                    seen.add(key)
        out.append(part)
    return ''.join(out)


def audit(html):
    return len(_P_ECHO.findall(html))
