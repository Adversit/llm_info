# 大模型信息获取系统 V3

## 项目结构

```
V3/
├── data/                 # 数据存储目录
├── log/                  # 日志文件目录
├── src/                  # 源代码目录
│   ├── data_collection/  # 数据收集模块
│   ├── data_processing/  # 数据处理模块
│   ├── ai_report/        # AI报告生成模块
│   └── email_sender/     # 邮件发送模块
├── config.json          # 配置文件
├── .env                  # 环境变量文件
└── README.md            # 项目说明文档
```

## 功能模块

### 1. 数据收集 (data_collection)
- 从各种数据源收集AI模型相关信息
- 支持API调用、网页抓取等方式

### 2. 数据处理 (data_processing)
- 清洗和预处理收集到的数据
- 数据格式标准化和存储

### 3. AI报告生成 (ai_report)
- 基于收集的数据生成智能报告
- 使用DeepSeek AI模型进行内容生成
- 支持多种报告格式

### 4. 邮件发送 (email_sender)
- 自动发送生成的报告
- 支持网易邮箱SMTP服务
- 支持批量发送和重试机制

## 配置说明

### config.json
包含系统的主要配置参数，如处理批次大小、超时设置、AI模型参数等。

### .env
包含敏感信息和环境变量，如数据库连接信息、DeepSeek API密钥、网易邮箱授权码等。
**注意：请根据实际情况修改.env文件中的配置项。**

## 配置指南

详细的配置说明请参考 `CONFIG_GUIDE.md` 文件，包括：
- DeepSeek API 密钥获取和配置
- 网易邮箱 SMTP 服务开启和授权码获取
- 配置文件参数说明

## 安装和使用

1. 安装依赖包
```bash
pip install -r requirements.txt
```

2. 配置环境变量
复制.env文件并填入正确的配置信息。

3. 运行系统
```bash
python main.py
```

## 注意事项

- 请确保所有API密钥和数据库连接信息正确配置
- 定期检查日志文件以监控系统运行状态
- 数据文件会存储在data目录中，请定期清理
