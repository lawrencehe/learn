# learn 目录：动画学习页工作区

这个目录专门存放「一个知识点 = 一个 HTML 动画学习页」。

## 核心约定

只要用户表达了**想弄懂某个知识**的意图，就调用 `learn-animate` skill（`.claude/skills/learn-animate/SKILL.md`），按其流程执行。触发表达包括但不限于：

- 我要学习 XXX / 我想学 XXX / 教我 XXX / learn XXX
- 帮我解释 XXX / 解释一下 XXX / XXX 是什么意思 / 讲讲 XXX
- 我不理解 XXX / 我不懂 XXX / 没搞明白 XXX / XXX 看不懂
- XXX 和 YYY 有什么区别 / XXX 是怎么工作的 / XXX 的原理是什么
- 其他任何"不懂、想搞懂"类的说法（中英文皆可）

执行结果：

1. 按内容分类，在 `/home/opc/learn/<类目>/` 下生成**一个自包含的 HTML 文件**，用**动画**把知识点讲得尽可能浅显易懂。
2. 每个页面都从统一骨架（`.claude/skills/learn-animate/template.html`）起步，接入全站外壳：**顶部导航条**（回首页 / 类目 / 标题 / 全局「重置」）由构建自动插入，页面实现 `window.resetPage()` 让重置生效；页面还必须有**末尾的练习题**（即时反馈 + 解析 + 得分）。
3. 页面做完后，**不用询问用户**，直接按下方「页面完成后：归类 + 发布」把它归入项目并部署到线上，最后把线上链接和本地链接一起发给用户。

## 页面完成后：归类 + 发布（必须）

每次新建、修改、改名或删除学习页后，都按顺序执行：

1. **归类**：页面必须放在 `/home/opc/learn/<类目>/<英文-kebab-case>.html`。在别处生成的页面（如 scratchpad、用户给的文件），要移动或复制到对应类目目录。确认 `<title>` 是简短主题名，并且有 `<meta name="description">`。
2. **新类目**（用户同意新增后才做）：创建目录，在 `scripts/build.mjs` 的 `CATEGORIES` 里加一项（id、中文名、图标字符、简介），在 `scripts/shell.mjs` 的 `ACCENTS` 里配主色，并同步更新本文件和 `.claude/rules/learn-html.md` 里的类目表。
3. **构建**：`npm run build`。它会把统一导航条同步进各页面源文件（`↻ 已同步导航条` 提示属正常，修改时间保持不变）。确认输出里各类目篇数符合预期，并处理 `⚠` 警告。
4. **部署**：`npm run deploy`，直接执行，不用确认。
5. **线上验证**：站点有登录门禁，未登录访问一律 303 跳到 `/login`。用 `curl -s -o /dev/null -w "%{http_code}" https://up.yiwei.website/<类目>/<文件名>` 返回 303 只说明部署在线；页面本身是否存在，以 `dist/<类目>/<文件名>.html` 已生成、构建输出篇数正确为准。改名或删除时，旧地址会变成 404（登录后可见），要告诉用户。
6. **留档**：`git add -A && git commit -m "<类目>: <主题>" && git push`（远程仓库 `git@github.com:lawrencehe/learn.git`，所有项目资料——html、CLAUDE.md、skills、rules、docs、脚本等——都推送到这里）。
7. **交付**：给出线上链接 `https://up.yiwei.website/<类目>/<文件名>`（不带 `.html`）和本地链接 `file:///home/opc/learn/<类目>/<文件名>.html`。

部署失败（凭据缺失、网络问题等）时，第 1、3、6 步照常完成（push 失败同样如实报告），把报错如实告诉用户，并说明页面暂时只在本地。

## 类目

| 类目 | 目录 | 内容 |
|---|---|---|
| math | `math/` | 数学 |
| english | `english/` | 英语 |
| model | `model/` | AI 模型、机器学习、大模型 |
| tech | `tech/` | 计算机技术、网络、数据结构与算法、编程 |
| chinese | `chinese/` | 语文（汉语）：古诗文、文学常识、字词、阅读与写作 |

都不合适时先问用户，再决定是否新增类目。

页面质量标准见 `.claude/rules/learn-html.md`。

## 例外

- 用户明确要求"直接在聊天里讲"或指定其他格式（PPT、Markdown、PDF 等）时，按用户要求来。
- 用户要求修改已有学习页时，编辑对应的现有文件，而不是新建。

## 其他

- 线上站点：https://up.yiwei.website（Cloudflare Workers 静态资源 + 登录门禁）。`worker/index.js` 先拦截所有请求：账号密码是 Cloudflare secret `AUTH_USER` / `AUTH_PASS`（用 `npm run cf -- secret put <名字>` 设置，切勿读取或输出），登录后发签名 Cookie，15 天有效，`/logout` 退出；改密码会让所有已登录设备失效。其他 wrangler 命令用 `npm run cf -- <命令>`，例如回滚用 `npm run cf -- rollback`。
- 部署凭据 `CLOUDFLARE_API_TOKEN`、`CLOUDFLARE_ACCOUNT_ID` 放在 `~/.config/cloudflare/up-learn.env`，由 `scripts/cf.sh` 读取，切勿读取或输出其内容。
- 本地调试 Worker（`npx wrangler dev`）用项目根目录的 `.dev.vars`（已 gitignore），里面只放测试值（`AUTH_USER=test`、`AUTH_PASS=test`、`VOCAB_ADMIN=test`），**不要放真实密码**；本地模拟的数据与线上隔离，不会动到线上学习记录。
- 只有各类目目录里的 `.html` 会被发布（见 `scripts/build.mjs`），网站首页（学科分类 + 搜索 + 最近更新）和各类目目录页都由该脚本自动生成，不要手写；新增类目时同步修改脚本里的 `CATEGORIES`，并在 `scripts/shell.mjs` 的 `ACCENTS` 里给它配一个主色（浅色、深色各一组）。
- 全站外壳（导航条、`--up-*` 设计变量、类目主色）只在 `scripts/shell.mjs` 一处定义，想改导航条样式就改这里，重新 build + deploy 后全站生效。不引入前端框架。网站 logo（`site/favicon.svg`、`site/apple-touch-icon.png`）和 `site/` 下其他文件原样发布到网站根目录。
- 发音音频：涉及读音的页面用 `npm run tts -- <类目>/<文件>.html` 生成内嵌 mp3。默认用 Google Cloud TTS Neural2（美音 en-US-Neural2-F + 英音 en-GB-Neural2-A），key 在 `~/.config/google/tts.env`（切勿读取或输出其内容）；没有 key 或加 `--engine=kokoro` 时用本地 Kokoro 模型（`~/.local/share/kokoro/`）。页面约定见 `scripts/tts.py` 开头的说明；普通单词由 Google 自行判断读音，多音词（如 close、live）要在 `audio-words` 清单里用 IPA 手动指定音标。
- 中考英语词汇（`english/zhongkao-vocab.html`）：用户每天发考纲书照片 → 照书转录成 `data/english-vocab/<学习日期>.json`（字段说明见 `scripts/vocab.py` 开头；手写笔记放 `nph`/`ntip`；每批同时出 8～12 道中考风格练习题放 `quiz`，考固定搭配、词形转换、易混词，含误区题和迁移题）→ `npm run vocab`（合并进页面 + 生成音频到 `site/audio/vocab/`）→ build/deploy/commit。页面数据不要手改。学习记录（复习轮次、易错本、每天做题结果、纸质卷）存在 Worker 的 Durable Object（`worker/vocab-store.js`，所有设备共用）。用户发来纸质卷照片时：`python3 scripts/vocab-admin.py sheet <卷号>` 看题目和答案 → 对照照片批改 → `python3 scripts/vocab-admin.py grade <卷号> --wrong 题号,… --typed "题号=写的答案|…"`（错题进易错本，复习卷记一轮）；用户要反馈时用 `python3 scripts/vocab-admin.py report [天数]` 读记录再写分析。家长专用记录页 `site/r-1cc9bc53/vocab-report.html`（不进任何目录，链接只给家长）；词汇页上不能出现“家长能看到记录/所有设备同步”之类的字样，孩子不该知道有记录。管理口令在 `~/.config/cloudflare/vocab-admin.env`（Worker secret `VOCAB_ADMIN`），切勿读取或输出。
- 150 实词（`chinese/classical-150-words.html` 打卡、`classical-150-quiz.html` 题库）的学习记录存在 Durable Object（`worker/wenyan-store.js`，规则在 `worker/wenyan-reduce.js`，页面端代码在 `scripts/wenyan-client.js`）。改这两个代码文件后跑 `python3 scripts/wenyan-merge.py` 内嵌进两个页面（`wy-sync` 标记之间勿手改）。家长页与英语共用 `site/r-1cc9bc53/vocab-report.html`（`#wy` 标签）；看记录用 `python3 scripts/vocab-admin.py wenyan [天数]`。两个页面上同样不能出现“家长能看到/所有设备同步”之类的字样。
- 文件名用简短的英文 kebab-case，例如 `tcp-sliding-window.html`、`rbtree.html`。生成前先 `ls` 看是否已有同主题文件。
