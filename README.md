# learning-notes · 学习练习集

> 我的编程学习练习汇总仓库。每个练习按**主题**归类,小而独立、随时可查。
> 大型 / 可部署的项目单独建仓库,不放这里(见文末)。

## 📚 目录导航

| 主题 | 练习 | 说明 |
|------|------|------|
| `python/` | [numpy-basics](python/numpy-basics) | NumPy 基础练习 |
| | [data-processing](python/data-processing) | Excel / 数据处理 |
| | [requests-price](python/requests-price) | requests 抓价格 |
| | [weather-tool](python/weather-tool) | 天气查询小工具 |
| `web/` | [fullstack-demo](web/fullstack-demo) | 前后端完整示例 |
| | [personal-cv-page](web/personal-cv-page) | 个人简历网页 |
| | [dash-demo](web/dash-demo) | Dash 可视化 |
| `crawler/` | [ctrip-hotel](crawler/ctrip-hotel) | 携程酒店爬虫 + 地理编码补全 |
| `ai/` | [gemini3-test](ai/gemini3-test) | Gemini 3 测试 |
| `ml/` | [kaggle-emotion](ml/kaggle-emotion) | Kaggle 情感分析 |
| `quant/` | [fund-basics](quant/fund-basics) | 量化基金入门 |
| `api/` | [googlemap](api/googlemap) | Google Map API |
| `tools/` | [github-drawio](tools/github-drawio) | draw.io 相关 |
| `java/` | [helloworld](java/helloworld) | Java 入门 |

## 🗂️ 组织约定

- **一个主题 = 一个顶层文件夹**(`python/`、`web/`…),全英文 `kebab-case`。
- **一个练习 = 主题下一个子文件夹**,名字用英文、不带空格和日期。
- 新增练习的标准流程见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 🔑 密钥与机密

本仓库**不含任何真实密钥**。需要 API Key 的脚本统一从环境变量读取,例如:

```bash
export AMAP_KEY=你的高德key
export BAIDU_AK=你的百度AK
```

## 🚀 独立仓库的大项目(不在本仓库)

| 项目 | 仓库 | 状态 |
|------|------|------|
| 个人主页 | `personal-homepage` | 待建 |
| 量化基金系统 | `quantitative-fund-system` | 待建 |
| 在线简历站 (CV) | `cv-website` | 待建 |
| AI Agent (Spring) | `ai-agent-spring` | 待建 |
