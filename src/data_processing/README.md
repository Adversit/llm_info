# 数据处理模块 (Data Processing Module)

## 模块概述

`data_processing` 模块是大模型信息获取系统的数据处理组件，负责处理和清洗 `data_collection` 模块收集的原始数据。该模块针对不同数据源的特点，提供专门的处理器来确保数据质量和一致性。

## 功能特点

### 🎯 **专业化处理**
- 针对不同数据源（网站爬虫、微信RSS、通用RSS）提供专门的处理器
- 每个处理器都针对其数据源的特点进行了优化

### 📅 **日期过滤**
- 智能日期解析，支持多种日期格式
- 只保留指定日期（默认昨天）的数据
- 确保数据的时效性

### 🧹 **文本清洗**
- 去除段前段后多余的空格
- 去除段内多余的换行符
- 清理HTML标签和实体
- 去除推广信息和版权声明

### 📊 **数据标准化**
- 统一提取 title、link、content、date 四个核心字段
- 去除重复数据
- 确保数据格式一致性

### 🔧 **统一管理**
- 提供统一的管理接口
- 支持批量处理和单独处理
- 可扩展架构，便于添加新的处理器

## 文件结构

```
src/data_processing/
├── __init__.py                    # 模块初始化文件
├── data_processing.py             # 数据处理统一管理器
├── web_scraper_processor.py       # 网站爬虫数据处理器
├── wechat_rss_processor.py        # 微信RSS数据处理器
├── general_rss_processor.py       # 通用RSS数据处理器
└── README.md                      # 本文档
```

## 核心组件介绍

### 1. data_processing.py - 统一管理器

**功能概述**：
- 统一管理所有数据处理器
- 提供命令行和程序接口
- 支持批量处理和结果合并
- 提供状态监控和汇总功能

**主要特性**：
- 🎛️ **统一接口**：一键运行所有或指定的处理器
- 📊 **状态监控**：实时监控处理器状态和文件状态
- 🔄 **批量处理**：支持同时处理多个数据源
- 📈 **结果合并**：自动合并不同源的处理结果
- 🔌 **可扩展性**：易于添加新的数据处理器

**使用方法**：
```bash
# 运行所有处理器
python data_processing.py

# 运行特定处理器
python data_processing.py --processor web_scraper

# 指定日期处理
python data_processing.py --date 20250903

# 合并所有结果
python data_processing.py --combine

# 查看状态
python data_processing.py --status
```

### 2. web_scraper_processor.py - 网站爬虫数据处理器

**功能概述**：
- 处理 `web_scraper_collector.py` 收集的数据
- 专门针对网站爬虫数据的特点进行优化
- 智能识别和清理网站特有的格式

**主要特性**：
- 🕷️ **网站适配**：处理各种网站的格式差异
- 🧹 **深度清洗**：去除网站特有的广告和推广内容
- 📝 **内容提取**：智能提取完整文章内容
- 🔍 **质量过滤**：确保标题和链接的完整性

**数据来源**：
- 输入文件：`data/{日期}/web_scraper_data.csv`
- 输出文件：`data/{日期}/processed_web_scraper_data.csv`

**处理逻辑**：
1. 加载原始数据
2. 按日期过滤（只保留指定日期的数据）
3. 提取核心字段并清理文本
4. 去除重复数据
5. 保存处理结果

### 3. wechat_rss_processor.py - 微信RSS数据处理器

**功能概述**：
- 处理 `wechat_rss_collector.py` 收集的数据
- 专门针对微信公众号文章的特点进行优化
- 清理微信特有的格式和推广内容

**主要特性**：
- 📱 **微信优化**：专门处理微信公众号文章格式
- 🔗 **链接处理**：兼容微信文章可能没有链接的情况
- 🧹 **格式清理**：去除微信特有的推广和关注提示
- 📊 **内容提取**：智能提取微信文章核心内容

**数据来源**：
- 输入文件：`data/{日期}/wechat_rss_collector.csv`
- 输出文件：`data/{日期}/processed_wechat_rss_data.csv`

**特殊处理**：
- 去除"阅读原文"等微信特有文字
- 清理公众号推广信息
- 处理微信emoji占位符
- 兼容无链接的文章记录

### 4. general_rss_processor.py - 通用RSS数据处理器

**功能概述**：
- 处理 `general_rss_collector.py` 收集的数据
- 支持各种RSS源的数据格式
- 提供语言过滤功能

**主要特性**：
- 🌐 **格式兼容**：支持各种RSS日期格式
- 🗂️ **语言过滤**：可选择保留特定语言的内容
- 🧹 **深度清洗**：去除版权声明和推广信息
- 📊 **丰富解析**：处理作者、标签等扩展信息

**数据来源**：
- 输入文件：`data/{日期}/general_rss_collector.csv`
- 输出文件：`data/{日期}/processed_general_rss_data.csv`

**高级功能**：
- 支持多种时区的日期解析
- 智能语言检测和过滤
- 处理HTML实体和标签残留
- 清理RSS特有的版权和来源信息

## 数据处理流程

### 1. 标准处理流程
```
原始数据加载 → 日期过滤 → 字段提取 → 文本清洗 → 去重处理 → 结果保存
```

### 2. 数据输入输出

**输入文件**（来自data_collection模块）：
```
data/{YYYYMMDD}/
├── web_scraper_data.csv         # 网站爬虫原始数据
├── wechat_rss_collector.csv     # 微信RSS原始数据
└── general_rss_collector.csv    # 通用RSS原始数据
```

**输出文件**（处理后的清洗数据）：
```
data/{YYYYMMDD}/
├── processed_web_scraper_data.csv      # 网站爬虫处理后数据
├── processed_wechat_rss_data.csv       # 微信RSS处理后数据
├── processed_general_rss_data.csv      # 通用RSS处理后数据
└── combined_processed_data_{YYYYMMDD}.csv  # 合并后的所有数据
```

### 3. 数据字段标准

**输出字段**（所有处理器统一）：
- `title`: 文章标题（已清洗）
- `link`: 文章链接
- `content`: 文章内容摘要（已清洗）
- `date`: 发布日期（标准化格式）
- `data_source`: 数据来源标识（仅合并文件中有）

## 使用指南

### 1. 快速开始

```bash
# 进入数据处理目录
cd src/data_processing

# 处理所有数据源
python data_processing.py

# 查看处理结果
python data_processing.py --summary
```

### 2. 单独处理特定数据源

```bash
# 只处理网站爬虫数据
python data_processing.py --processor web_scraper

# 只处理微信RSS数据
python data_processing.py --processor wechat_rss

# 只处理通用RSS数据
python data_processing.py --processor general_rss
```

### 3. 指定日期处理

```bash
# 处理特定日期的数据
python data_processing.py --date 20250903

# 处理并合并结果
python data_processing.py --date 20250903 --combine
```

### 4. 高级选项

```bash
# 不保存文件（仅测试）
python data_processing.py --no-save

# 过滤特定语言（仅适用于通用RSS）
python data_processing.py --processor general_rss --filter-languages zh en

# 按类型批量处理
python data_processing.py --types web_scraper wechat_rss

# 检查源文件状态
python data_processing.py --check-files
```

### 5. 程序接口使用

```python
from src.data_processing import DataProcessingManager

# 创建管理器
manager = DataProcessingManager()

# 处理所有数据源
results = manager.run_all_processors()

# 处理特定数据源
web_data = manager.run_processor('web_scraper')

# 合并处理结果
combined_df = manager.combine_processed_data(results)

# 保存合并结果
manager.save_combined_data(combined_df)
```

### 6. 单独使用处理器

```python
from src.data_processing import WebScraperProcessor

# 创建处理器
processor = WebScraperProcessor()

# 处理指定日期的数据
result = processor.run(target_date='20250903')

# 获取文件路径
source_path = processor.get_source_file_path('20250903')
processed_path = processor.get_processed_file_path('20250903')
```

## 配置和扩展

### 1. 添加新的数据处理器

**步骤1：创建处理器类**
```python
class NewDataProcessor:
    def __init__(self, data_dir: str = None):
        # 初始化逻辑
        pass
    
    def get_source_file_path(self, target_date: str = None) -> str:
        # 返回源文件路径
        pass
    
    def get_processed_file_path(self, target_date: str = None) -> str:
        # 返回处理后文件路径
        pass
    
    def run(self, target_date: str = None, save: bool = True) -> pd.DataFrame:
        # 处理逻辑
        pass
```

**步骤2：注册到管理器**
```python
manager.add_processor(
    name='new_processor',
    processor_class=NewDataProcessor,
    description='新数据处理器',
    source_file='new_data.csv',
    processed_file='processed_new_data.csv'
)
```

### 2. 自定义文本清洗规则

每个处理器的 `clean_text()` 方法可以根据需要自定义：

```python
def clean_text(self, text: str) -> str:
    # 基础清洗
    text = text.strip()
    
    # 自定义规则
    custom_patterns = [
        r'特定推广文字.*?$',
        r'特定格式.*?$'
    ]
    
    for pattern in custom_patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    
    return text
```

### 3. 自定义日期解析

可以在 `_parse_date_string()` 方法中添加新的日期格式：

```python
date_formats = [
    "%Y-%m-%d",
    "%Y年%m月%d日",
    # 添加新格式
    "%Y.%m.%d",
    "%m-%d-%Y"
]
```

## 监控和调试

### 1. 日志文件

```
log/
├── data_processing_manager.log     # 主管理器日志
├── web_scraper_processor.log       # 网站爬虫处理器日志
├── wechat_rss_processor.log        # 微信RSS处理器日志
└── general_rss_processor.log       # 通用RSS处理器日志
```

### 2. 状态检查

```bash
# 查看处理器状态
python data_processing.py --status

# 查看文件状态
python data_processing.py --check-files

# 查看处理结果汇总
python data_processing.py --summary
```

### 3. 调试模式

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# 然后运行处理器
processor = WebScraperProcessor()
result = processor.run()
```

## 性能优化

### 1. 内存优化
- 使用pandas进行大数据量处理
- 分批处理大文件
- 及时释放不需要的变量

### 2. 处理速度
- 并行运行多个处理器
- 优化正则表达式
- 使用更高效的字符串操作

### 3. 存储优化
- 使用CSV格式便于后续处理
- UTF-8编码确保中文兼容性
- 合理的文件命名便于管理

## 故障排除

### 1. 常见问题

**文件不存在错误**：
- 检查data_collection是否正常运行
- 确认日期参数是否正确
- 验证文件路径配置

**编码错误**：
- 检查源文件编码格式
- 确认系统支持UTF-8
- 尝试不同的编码设置

**日期解析失败**：
- 检查源数据的日期格式
- 添加新的日期格式支持
- 使用collected_at字段作为备选

**内存不足**：
- 分批处理大文件
- 增加系统内存
- 优化数据结构

### 2. 调试方法

**单独测试处理器**：
```bash
python web_scraper_processor.py
python wechat_rss_processor.py
python general_rss_processor.py
```

**检查数据质量**：
```python
import pandas as pd

# 读取处理前后的数据对比
original = pd.read_csv('web_scraper_data.csv')
processed = pd.read_csv('processed_web_scraper_data.csv')

print(f"原始数据: {len(original)} 条")
print(f"处理后数据: {len(processed)} 条")
```

## 版本历史

- **v1.0**: 基础数据处理功能
- **v1.1**: 添加统一管理器
- **v1.2**: 优化文本清洗算法
- **v1.3**: 添加语言过滤功能

---

**维护者**: 数据处理团队  
**最后更新**: 2025年9月4日  
**版本**: v1.3
