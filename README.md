# 润泽说·少儿启蒙国学读本《三字经》

本书为《三字经》**二百零一课通释样书**：以「立人 1–78／知世 79–154／劝学 155–201」三类、十二段次第重排通行本，共 201 课、402 图位、页码 2–403。每课**少儿共读页与成人研学页两栏对读**——左少儿（4–9 岁亲子共读）、右成人（家长与成人读者研学），网页中上下相接，打印／PDF 中对开。

每课主线：一句原文 → 真实典故 → 白话浅解 → 成长启示；含田字格（古法竖排）、字源小课堂、成人研学·古今汇观、双卡对照、家长栏与配图。

## 入口

- 首页（201 课目录）：<https://q1z2q3-debug.github.io/daokedao-sanzijing/>
- 全本单文件：<https://q1z2q3-debug.github.io/daokedao-sanzijing/book.html>
- 附录（次第链条与经文对照）：<https://q1z2q3-debug.github.io/daokedao-sanzijing/appendix.html>
- 仓库：<https://github.com/q1z2q3-debug/daokedao-sanzijing>

## 三类骨架

- **立人（1–78）**：蒙以养正、孝悌为先、三才五常、六谷六畜、七情八音、九族十义等。
- **知世（79–154）**：训蒙讲究、四书六经、诸子、读史（含读史续编 149–154）。
- **劝学（155–201）**：勤学故事与劝勉，收于「有为者，亦若是」。

## 构建与校验

```bash
python3 tools/verify.py        # 结构校验：课页数、插图、占位框、页码、死链等
python3 tools/check_live.py    # 线上核对（--all 含每课）
python3 tools/build_book.py    # 总装：重出单课页与合册（--check 只比对不写盘）
```

自动化流水线见 [`AUTOMATION.md`](AUTOMATION.md)；体例规格见 [`SPEC.md`](SPEC.md)。Pages 走 `main:/docs` 部署。

## 资产规程

- **安装包只走 Release**：APK 不入库、不经 GitHub Pages 分发；下载链接一律指向本仓 GitHub Release 资产，`apk/versions/` 仅作本地历代归档，不提交二进制。
- **图片一律 WebP**：位图优先导出 `.webp`；`.jpg/.png` 大图不进单文件 HTML 与 APK 包体。
- **不嵌 base64 大图**：单文件 HTML 与 APK 内只允许小图标／内联 SVG 走 base64，整幅插图外置为 WebP 或构建期资源。

## 许可

正文依 [CC BY-NC-SA 4.0](LICENSE)（见 `LICENSE`），构建代码 MIT（见 `LICENSE-CODE`）。
- 正文内容、注释、译文、图版：署名、非商业、相同方式共享，依根级 `LICENSE`。
- 本仓 `tools/`、`scripts/`、`app/` 内的构建代码与脚本：依 `LICENSE-CODE`（MIT）。

## 版本

当前版本见根级 [`VERSION`](VERSION)；变更记录见 [`CHANGELOG.md`](CHANGELOG.md)。
