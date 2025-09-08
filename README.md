# 大模型信息获取系统 V3 - 使用指南

## 🚀 快速开始

### 1. 环境准备

```bash
# 安装必要的依赖
pip install feedparser pandas requests python-dotenv

# 配置环境变量（编辑 .env 文件）
DEEPSEEK_API_KEY=sk-your-api-key-here
DEEPSEEK_API_BASE=https://api.deepseek.com/v1

# 邮件配置（网易邮箱）
SMTP_HOST=smtp.163.com
SMTP_USER=your_email@163.com
SMTP_PASSWORD=your_email_password
EMAIL_FROM=your_email@163.com
EMAIL_TO=recipient1@email.com,recipient2@email.com
```

### 2. 检查系统状态

```bash
# 检查依赖模块
python main.py --check-deps

# 测试邮件连接
python main.py --test-email
```

### 3. 运行完整流程

```bash
# 运行所有阶段（默认处理昨天的数据）
python main.py

# 指定日期运行
python main.py --date 20250903

# 一键快速启动
python quick_start.py
```

## 📋 功能模块说明

### 🔄 四个主要阶段

#### 阶段1: 数据收集 (collect)
- **网站爬虫**: 爬取指定网站的AI相关新闻
- **微信RSS**: 收集微信公众号RSS源
- **通用RSS**: 收集非微信的各类RSS源
- **API采集**: 通过API获取数据（如Twitter/X API）

```bash
# 仅运行数据收集
python main.py --stage collect
```

#### 阶段2: 数据处理 (process)
- **数据清洗**: 去除重复、格式化文本
- **日期过滤**: 只保留指定日期的数据
- **内容提取**: 提取标题、链接、正文等关键信息
- **数据标准化**: 统一数据格式

```bash
# 仅运行数据处理
python main.py --stage process --date 20250903
```

#### 阶段3: AI报告生成 (report)
- **智能分析**: 使用DeepSeek API分析新闻内容
- **分类整理**: 按四个维度分类（大模型、公司、人物、算力）
- **摘要生成**: 生成每条新闻的AI摘要
- **报告格式**: 生成JSON和HTML两种格式

```bash
# 仅生成AI报告
python main.py --stage report --format html

# 生成指定格式的报告
python main.py --stage report --format json
python main.py --stage report --format both  # 默认
```

#### 阶段4: 邮件发送 (email)
- **HTML邮件**: 发送美观的HTML格式报告
- **附件支持**: 同时作为附件和嵌入内容发送
- **多收件人**: 支持发送给多个收件人
- **链接保护**: 所有链接可点击跳转

```bash
# 仅发送邮件
python main.py --stage email --date 20250903

# 运行报告生成但不发送邮件
python main.py --stage report --no-email
```

## 🎯 使用场景

### 场景1: 每日自动化运行
```bash
# 完整流程（推荐用于定时任务）
python main.py --stage all
```

### 场景2: 数据补全
```bash
# 重新处理指定日期的数据
python main.py --stage process --date 20250901
python main.py --stage report --date 20250901
```

### 场景3: 仅生成报告
```bash
# 基于已有数据生成报告
python main.py --stage report --date 20250903 --format html
```

### 场景4: 测试和调试
```bash
# 检查各个模块状态
python main.py --check-deps
python main.py --test-email

# 生成报告但不发送邮件
python main.py --stage report --no-email
```

## 📁 输出文件结构

```
project/
├── data/                           # 数据目录
│   └── 20250903/                  # 按日期组织
│       ├── web_scraper_data.csv       # 原始爬虫数据
│       ├── wechat_rss_collector.csv   # 原始微信RSS数据
│       ├── general_rss_collector.csv  # 原始通用RSS数据
│       ├── processed_web_scraper_data.csv     # 处理后的爬虫数据
│       ├── processed_wechat_rss_data.csv      # 处理后的微信RSS数据
│       ├── processed_general_rss_data.csv     # 处理后的通用RSS数据
│       ├── combined_processed_data.csv        # 合并后的处理数据
│       └── ai_report_20250903.json           # AI分析报告(JSON)
├── reports/                        # 报告目录
│   └── ai_report_20250903.html    # HTML格式报告
└── log/                           # 日志目录
    └── app.log                    # 运行日志
```

## ⚡ 性能和注意事项

### API限制
- **DeepSeek API**: 有请求频率限制，系统会自动控制调用间隔
- **RSS源**: 部分RSS源可能有访问频率限制
- **邮件发送**: SMTP服务可能有每日发送限制

### 数据量建议
- **单日数据**: 建议控制在500条新闻以内
- **API调用**: 系统会自动分批处理大量数据
- **邮件大小**: HTML报告超过500KB时会跳过嵌入正文

### 故障处理
- **模块导入失败**: 系统会跳过无法导入的模块，继续运行其他阶段
- **API调用失败**: 会记录错误日志，但不会中断其他处理
- **邮件发送失败**: 不会影响报告生成，可稍后重新发送

## 🔧 自定义配置

### 修改配置文件 (config.json)
```json
{
  "paths": {
    "data_dir": "./data",
    "log_dir": "./log"
  },
  "ai_report": {
    "output_dir": "./reports",
    "deepseek": {
      "model": "deepseek-chat",
      "max_tokens": 4000,
      "temperature": 0.1
    }
  }
}
```

### 添加新的数据源
1. 在 `src/data_collection/` 中添加新的收集器
2. 在 `src/data_processing/` 中添加对应的处理器
3. 更新配置文件

## 📞 技术支持

如果遇到问题：
1. 查看 `log/app.log` 日志文件
2. 运行 `python main.py --check-deps` 检查依赖
3. 运行 `python main.py --test-email` 测试邮件配置
4. 检查 `.env` 文件中的API密钥配置

## 🎯 最佳实践

1. **定时运行**: 建议每天凌晨运行前一天的数据处理
2. **数据备份**: 定期备份 `data/` 目录中的重要数据
3. **日志监控**: 监控 `log/app.log` 文件，及时发现问题
4. **API额度**: 监控DeepSeek API的使用额度
5. **邮件测试**: 定期测试邮件发送功能
