# MoonTV-SUB · 影视资源订阅

影视资源订阅 · 极客极简 · 一键接入
为 EchoTV、DecoTV、LunaTV 等 MoonTV 衍生项目提供多版本订阅源，一键添加，持续更新。

[![GitHub Repo stars](https://img.shields.io/github/stars/quan-ge/MoonTV-SUB)](https://github.com/quan-ge/MoonTV-SUB) [![GitHub forks](https://img.shields.io/github/forks/quan-ge/MoonTV-SUB)](https://github.com/quan-ge/MoonTV-SUB) ![MoonTV-SUB](https://img.shields.io/badge/MoonTV-SUB-blue) [![GitHub](https://img.shields.io/badge/github-repo-blue?logo=github)](https://github.com/quan-ge/MoonTV-SUB)

上次更新时间：![GitHub last commit](https://img.shields.io/github/last-commit/quan-ge/MoonTV-SUB?style=flat)

👨‍💻 [前往 GitHub 查看源码](https://github.com/quan-ge/MoonTV-SUB)

---

## ⚡ 一键快速订阅

内容太多不想看？推荐直接复制「精选版」订阅链接使用。

```text
https://moontvsub.120322.xyz/sub/sub_best
```

---

## 📊 订阅版本一览

| 版本 | ID | R18 源 | 影视源 | 源数量 | 上次更新 |
| :--- | :--- | :---: | :---: | ---: | ---: |
| 默认 | `sub` | ❌ | ✅ | 24 | 26.11.29 |
| R18 版 | `sub_r18` | ✅ | ❌ | 28 | 26.11.29 |
| 精简版 | `sub_lite` | 部分 | 部分 | 30 | 26.11.29 |
| **精选（推荐）** | `sub_best` | 部分 | 部分 | 49 | 26.11.29 |
| 完整版 | `sub_all` | ✅ | ✅ | 104 | 26.11.29 |

> ✅ 包含　❌ 不包含

---

## 📦 订阅详情

### 精选 `sub_best`（推荐）

- 从完整版中测速挑选出的最快约 50 个源（当前 47 个，含普通和 R18）。
- 兼顾速度与资源丰富度，日常使用体验最佳。
- （该源由 QGBOT 自动生成）

```text
https://moontvsub.120322.xyz/sub/sub_best
```

### 精简版 `sub_lite`（推荐）

- 精选 15 个 R18 + 15 个普通源（共 30 个）。
- 适合追求极致加载速度、不想被过多重复结果干扰的用户。
- （该源由 QGBOT 自动生成）

```text
https://moontvsub.120322.xyz/sub/sub_lite
```

### 默认 `sub`

- 纯普通影视源，已剔除所有 R18 源。
- 资源站可能夹带少量非目标内容，属源站行为。~~人话：如果还有 R18 内容跟我没关系~~
- （该源由 QGBOT 自动生成）

```text
https://moontvsub.120322.xyz/sub/sub
```

### R18 版 `sub_r18`

- 纯 R18 源，已剔除所有普通影视源。
- 懂的都懂。
- （该源由 QGBOT 自动生成）

```text
https://moontvsub.120322.xyz/sub/sub_r18
```

### 完整版 `sub_all`

- 包含所有普通源和 R18 源（共 102 个）。
- ⚠️ 过多的源会拖慢加载速度，甚至导致部署失败，请按需选用。
- （该源由 QGBOT 自动生成）

```text
https://moontvsub.120322.xyz/sub/sub_all
```

---

## 📖 详细文档

- [订阅文档（说明 / 备注）](./doc/a.html)
- [支持的项目 / APP 兼容性列表](./doc/b.html)
- [不支持订阅时如何手动导入](./doc/c.html)

---

## 免责声明

本项目仅供技术交流与学习使用，下载或保存后须在半小时内删除文件。所有资源均来源于互联网公开数据，一切数据与本项目无关。请勿用于商业用途。如因使用本订阅源产生的任何版权纠纷，本项目概不负责。

<script>
document.addEventListener('DOMContentLoaded', function () {
  function fallback(text, cb) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.top = '-1000px';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); cb(); } catch (e) {}
    document.body.removeChild(ta);
  }
  function copy(text, btn) {
    var done = function () {
      btn.textContent = '已复制';
      setTimeout(function () { btn.textContent = '复制'; }, 1200);
    };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(done).catch(function () { fallback(text, done); });
    } else {
      fallback(text, done);
    }
  }
  document.querySelectorAll('pre').forEach(function (pre) {
    if (pre.querySelector('.md-copy-btn')) return;
    var code = pre.querySelector('code');
    if (!code) return;
    pre.style.position = 'relative';
    var b = document.createElement('button');
    b.className = 'md-copy-btn';
    b.type = 'button';
    b.textContent = '复制';
    b.style.cssText = 'position:absolute;top:6px;right:6px;padding:2px 8px;font-size:12px;cursor:pointer;border:1px solid #d0d7de;border-radius:6px;background:#fff;color:#2563eb;';
    b.addEventListener('click', function () { copy(code.innerText, b); });
    pre.appendChild(b);
  });
});
</script>
