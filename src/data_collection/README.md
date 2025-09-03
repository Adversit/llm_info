# 数据收集模块 (Data Collection Module)

## 模块概述

`data_collection` 模块是大模型信息获取系统的核心数据收集组件，负责从多种数据源获取AI相关的热点信息和新闻。该模块采用模块化设计，支持多种数据源的并行收集，并提供统一的数据处理接口。

## 文件结构

```
src/data_collection/
├── __init__.py                  # 模块初始化文件
├── data_processing.py           # 数据处理统一管理器
├── web_scraper_collector.py     # 网站爬虫收集器
├── wechat_rss_collector.py      # 微信RSS收集器
├── general_rss_collector.py     # 通用RSS收集器
├── x_api_collector.py           # X(Twitter) API收集器
└── README.md                    # 本文档
```

## 核心文件介绍

### 1. data_processing.py - 数据处理统一管理器

**功能概述**：
- 统一管理所有数据收集器
- 提供命令行和程序接口
- 支持按类别、按收集器运行数据收集任务
- 提供数据状态监控和汇总功能

**主要特性**：
- 🔧 **统一接口**：提供一致的API来管理所有数据收集器
- 📊 **状态监控**：实时监控各收集器的运行状态
- 🎯 **灵活控制**：支持启用/禁用特定收集器
- 📈 **数据汇总**：提供数据收集结果的统计分析
- 🔌 **可扩展性**：易于添加新的数据收集器

**使用方法**：
```bash
# 运行所有收集器
python data_processing.py

# 运行特定收集器
python data_processing.py --collector web_scraper

# 按类别运行
python data_processing.py --category rss

# 查看状态
python data_processing.py --status

# 查看数据汇总
python data_processing.py --summary 20250902
```

**程序接口**：
```python
from data_processing import DataProcessor

processor = DataProcessor()
all_data = processor.run_all_collectors()
web_data = processor.run_collector('web_scraper')
```

### 2. web_scraper_collector.py - 网站爬虫收集器

**功能概述**：
- 爬取指定网站的AI相关新闻和文章
- 智能识别AI热点新闻内容
- 支持多种网站结构的适配

**主要特性**：
- 🕷️ **智能爬虫**：自动识别网站结构，提取文章内容
- 🎯 **AI内容过滤**：只收集与AI相关的热点新闻
- 🔄 **重试机制**：网络异常时自动重试
- ⏱️ **延迟控制**：避免对目标网站造成压力
- 📝 **完整内容**：支持获取文章完整内容

**数据输出**：
- 文件路径：`data/{昨天日期}/web_scraper_data.csv`
- 包含字段：标题、内容、日期、链接、来源等

**配置示例**：
```json
{
  "data_collection": {
    "web_scraper": {
      "enabled": true,
      "target_sites": [
        {
          "name": "量子位",
          "base_url": "https://www.qbitai.com",
          "enabled": true
        }
      ]
    }
  }
}
```

### 3. wechat_rss_collector.py - 微信RSS收集器

**功能概述**：
- 收集微信公众号的RSS源信息
- 专门针对微信内容生态优化
- 支持多个微信RSS源的批量收集

**主要特性**：
- 📱 **微信专用**：专门为微信公众号RSS源设计
- 🔄 **批量收集**：支持多个RSS源并行处理
- 📊 **内容解析**：智能解析微信文章内容
- ⚡ **高效处理**：优化的RSS解析算法
- 🛡️ **错误处理**：完善的异常处理机制

**数据输出**：
- 文件路径：`data/{昨天日期}/wechat_rss_collector.csv`
- 包含字段：标题、日期、内容、链接、来源分类等

**RSS源配置**：
```json
{
  "wechat_rss_sources": [
    {
      "name": "AI科技大本营",
      "rss_url": "https://rsshub.app/wechat/mp/...",
      "enabled": true,
      "category": "AI技术"
    }
  ]
}
```

### 4. general_rss_collector.py - 通用RSS收集器

**功能概述**：
- 收集非微信的各类RSS源信息
- 支持国内外主流科技媒体RSS源
- 提供分类管理和筛选功能

**主要特性**：
- 🌐 **全球覆盖**：支持国内外各类RSS源
- 📂 **分类管理**：按类别组织不同的RSS源
- 🔍 **智能筛选**：自动过滤相关内容
- 📈 **数据丰富**：提取作者、标签等元数据
- 🎛️ **灵活配置**：支持按类别启用/禁用

**数据输出**：
- 文件路径：`data/{昨天日期}/general_rss_collector.csv`
- 包含字段：标题、日期、内容、链接、来源、作者、标签等

**支持的RSS源类别**：
- **AI公司动态**：OpenAI、Google AI、Microsoft AI等
- **科技新闻**：TechCrunch、The Verge、Wired等
- **国内AI**：百度AI、阿里云AI、腾讯AI等
- **行业分析**：AI Business、AI News等

### 5. x_api_collector.py - X(Twitter) API收集器

**功能概述**：
- 通过X(Twitter) API收集相关推文
- 监控AI领域的热门话题和讨论
- 实时获取行业动态和观点

**主要特性**：
- 🐦 **实时监控**：获取最新的AI相关推文
- 🔥 **热点追踪**：识别热门话题和趋势
- 👥 **KOL关注**：监控行业意见领袖
- 📊 **数据分析**：提供推文统计和分析
- 🔒 **API管理**：完善的API限制和错误处理

## 数据流程

### 1. 数据收集流程
```
配置加载 → 收集器初始化 → 数据获取 → 内容过滤 → 数据清洗 → 文件保存
```

### 2. 数据存储结构
```
data/
└── {YYYYMMDD}/                 # 按日期组织
    ├── web_scraper_data.csv    # 网站爬虫数据
    ├── wechat_rss_collector.csv # 微信RSS数据
    ├── general_rss_collector.csv # 通用RSS数据
    └── x_api_data.csv          # X API数据
```

### 3. 数据字段说明

**通用字段**：
- `title`: 标题
- `content`: 内容摘要
- `date`: 发布日期
- `link`: 原文链接
- `source`: 数据源名称
- `source_category`: 源分类
- `collected_at`: 收集时间

**扩展字段**（部分收集器）：
- `author`: 作者
- `tags`: 标签
- `source_type`: 收集器类型

## 配置管理

### 主配置文件 (config.json)
```json
{
  "data_collection": {
    "web_scraper": {
      "enabled": true,
      "timeout": 15,
      "max_retries": 3,
      "target_sites": [...]
    },
    "wechat_rss": {
      "enabled": true,
      "rss_sources_file": "./config/wechat_rss_sources.json",
      "max_items_per_source": 50
    },
    "general_rss": {
      "enabled": true,
      "rss_sources_file": "./config/general_rss_sources.json",
      "max_items_per_source": 50
    }
  }
}
```

### RSS源配置文件
- `config/wechat_rss_sources.json`: 微信RSS源配置
- `config/general_rss_sources.json`: 通用RSS源配置

## 使用指南

### 1. 快速开始
```bash
# 进入项目目录
cd src/data_collection

# 运行所有收集器
python data_processing.py

# 查看结果
python data_processing.py --summary
```

### 2. 定制化收集
```bash
# 只收集RSS数据
python data_processing.py --category rss

# 只运行网站爬虫
python data_processing.py --collector web_scraper

# 不保存文件（仅测试）
python data_processing.py --no-save
```

### 3. 状态监控
```bash
# 查看收集器状态
python data_processing.py --status

# 查看特定日期的数据汇总
python data_processing.py --summary 20250902
```

### 4. 程序集成
```python
from data_processing import DataProcessor

# 创建处理器
processor = DataProcessor()

# 运行特定收集器
web_data = processor.run_collector('web_scraper')

# 获取状态信息
status = processor.get_collectors_status()

# 添加新收集器
processor.add_collector('new_source', NewCollector, '新数据源')
```

## 扩展指南

### 添加新的数据收集器

1. **创建收集器类**：
```python
class NewCollector:
    def __init__(self, config):
        self.config = config
    
    def collect_data(self):
        # 实现数据收集逻辑
        return data_list
    
    def save_to_csv(self, data, filename=None):
        # 实现数据保存逻辑
        return filepath
```

2. **注册到数据处理器**：
```python
processor.add_collector('new_collector', NewCollector, '新收集器描述')
```

3. **更新配置文件**：
```json
{
  "data_collection": {
    "new_collector": {
      "enabled": true,
      "custom_param": "value"
    }
  }
}
```

### 添加新的数据源

1. **RSS源**：编辑对应的RSS配置文件
2. **网站**：在web_scraper配置中添加新站点
3. **API源**：创建新的API收集器

## 日志和监控

### 日志文件
- `log/data_processor.log`: 主处理器日志
- `log/web_scraper.log`: 网站爬虫日志

### 监控指标
- 数据收集成功率
- 各源数据量统计
- 处理时间和性能
- 错误率和异常情况

## 注意事项

1. **网络环境**：确保网络连接稳定，部分国外网站可能需要代理
2. **配置文件**：确保所有配置文件格式正确，路径有效
3. **存储空间**：定期清理历史数据，避免磁盘空间不足
4. **API限制**：注意各API的调用限制，避免超出配额
5. **更新维护**：定期检查RSS源有效性，更新失效链接

## 故障排除

### 常见问题

1. **RSS源无法访问**：
   - 检查网络连接
   - 验证RSS URL有效性
   - 确认User-Agent设置

2. **网站爬虫失败**：
   - 检查网站结构是否变化
   - 验证选择器配置
   - 确认反爬虫策略

3. **数据保存失败**：
   - 检查磁盘空间
   - 验证文件权限
   - 确认目录结构

4. **配置文件错误**：
   - 验证JSON格式
   - 检查文件路径
   - 确认编码格式

### 调试方法

1. **启用详细日志**：
```python
logging.basicConfig(level=logging.DEBUG)
```

2. **单独测试收集器**：
```bash
python web_scraper_collector.py
python wechat_rss_collector.py
python general_rss_collector.py
```

3. **检查配置**：
```bash
python data_processing.py --status
```

## 性能优化

1. **并行处理**：各收集器可并行运行
2. **缓存机制**：避免重复请求相同内容
3. **增量更新**：只获取新增或更新的内容
4. **资源限制**：控制并发数和请求频率

## 版本历史

- **v1.0**: 基础数据收集功能
- **v2.0**: 添加统一管理器
- **v3.0**: 支持多源并行收集，优化存储结构

---

**维护者**: 项目开发团队  
**最后更新**: 2025年9月3日  
**版本**: v3.0
