# 新练习的标准流程

> 这套流程让仓库长期保持整洁,后续再多练习也不乱。

## 1. 放在哪?

先判断这是「练习」还是「正式项目」:

- **小练习 / 学习 demo** → 放进本仓库对应主题文件夹。
- **能独立部署 / 会长期维护 / 想放进简历** → **单独建一个仓库**,别塞进来。

## 2. 加一个练习(本仓库内)

```bash
# 1) 选主题,建练习文件夹(全英文,kebab-case,不带日期/空格)
mkdir -p python/my-new-practice
cd python/my-new-practice

# 2) 写代码 + 一个 README.md(说明:学了啥、怎么跑)

# 3) 回到根目录,在 README.md 的目录表里加一行链接

# 4) 提交(信息用 "类型: 描述")
git add .
git commit -m "feat(python): add my-new-practice"
git push
```

## 3. 命名规范

| 对象 | 规范 | 例子 |
|------|------|------|
| 文件夹 / 仓库 | 英文 `kebab-case` | `web-crawler`、`numpy-basics` |
| 分支 | `类型/简述` | `feat/add-login`、`fix/typo` |
| commit | `类型: 描述` | `feat: 新增爬虫`、`fix: 修复编码` |

commit 常用类型:`feat`(新功能)、`fix`(修复)、`docs`(文档)、`refactor`(重构)、`chore`(杂项)。

## 4. 三条铁律

1. **绝不提交密钥**:API Key、cookie、密码一律走环境变量 / `.env`(`.env` 已被 `.gitignore` 忽略)。
2. **绝不提交垃圾**:`node_modules/`、`__pycache__/`、浏览器缓存、构建产物——交给 `.gitignore`。
3. **每个练习配一句 README**:三个月后的你会感谢现在的你。

## 5. 开一个独立项目仓库(大项目)

```bash
mkdir my-project && cd my-project
git init
# ... 写代码,加 README.md / .gitignore ...
git add . && git commit -m "init: 项目初始化"
gh repo create my-project --public --source=. --push   # 或在网页建库后 git remote add
```
