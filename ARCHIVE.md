# 归档说明（_archive 已迁出）

本主库历史上的旧样张、历史课数样书与未入书孤儿图，已于 **2026-12-02** 从工作树与索引迁出，
统一存放于独立归档仓，主库不再内置这些大体积历史资产。

## 归档仓

- 地址：https://github.com/q1z2q3-debug/daokedao-archive
- 迁出日期：2026-12-02
- 原主库相对路径：`_archive/`
  - `_archive/旧样张与旧课数样书/`：历代课数合览样张、单课旧样张
  - `_archive/孤儿图（46张，未入书）/`：未入书配图与说明清单

## 还原方式

```bash
# 在主库根目录下，取回归档内容并复原到 _archive/
git clone https://github.com/q1z2q3-debug/daokedao-archive.git
cp -r daokedao-archive/* ./_archive/
```

## 历史版本检出

迁出仅移除了当前工作树与索引中的副本；这些历史版本与旧样张**仍可在本主库的 git 历史中检出**：

```bash
git log --oneline -- _archive
git checkout <旧提交> -- _archive
```

## 保留在主库的构建源文件

总装第 1–5 课原页所依赖的两份源文件已迁入主库 `tools/base/`，不再依赖 `_archive/`：

- `tools/base/三字经·样书·五课合览.html`
- `tools/base/三字经·第五课样张.html`

构建脚本查找优先级：`tools/base/` → 仓库根目录 →（历史回退）`_archive/`。
