# 网站爬虫收集器使用指南

## 功能概述

网站爬虫收集器 (`WebScraperCollector`) 是一个专门用于爬取大模型相关热点信息的网站内容收集器。它支持多个网站的自动爬取，智能识别AI相关内容，并提供灵活的配置选项。

## 主要特性

### 1. 多网站支持
- **机器之心** - AI行业权威资讯
- **AI科技大本营** - CSDN AI频道
- **36氪AI** - 创投科技AI资讯
- **雷锋网AI** - AI技术深度报道

### 2. 智能内容识别
自动识别包含以下关键词的内容：
```
AI, 人工智能, 机器学习, 深度学习, 神经网络
ChatGPT, GPT, LLM, 大模型, 语言模型
自然语言处理, NLP, 计算机视觉, 数据科学
Transformer, BERT, 生成式AI, AGI
智能助手, 机器人, 自动化, 算法
OpenAI, Google AI, 百度AI, 阿里云AI
腾讯AI, 字节跳动, Claude, Gemini
```

### 3. 防封机制
- 随机延迟请求 (1-3秒)
- 真实浏览器User-Agent
- 自动重试机制
- 请求超时保护

### 4. 灵活配置
支持自定义：
- 目标网站列表
- CSS选择器
- 请求头信息
- 延迟时间范围
- 重试次数

## 配置说明

### config.json 配置
```json
{
  "web_scraper": {
    "enabled": true,
    "timeout": 15,
    "delay_range": [1, 3],
    "max_retries": 3,
    "headers": {
      "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    },
    "target_sites": [
      {
        "name": "机器之心",
        "base_url": "https://www.jiqizhixin.com",
        "enabled": true,
        "pages": [
          {
            "url": "/",
            "type": "article_list"
          }
        ],
        "selectors": {
          "article_item": ".article-item, .news-item",
          "title": "h2 a, h3 a, .title a",
          "link": "a",
          "summary": ".summary, .excerpt",
          "date": ".date, .time"
        }
      }
    ]
  }
}
```

### 选择器配置说明
- `article_item`: 文章项容器的CSS选择器
- `title`: 标题元素的CSS选择器
- `link`: 链接元素的CSS选择器
- `summary`: 摘要/描述元素的CSS选择器
- `date`: 日期元素的CSS选择器

## 使用方法

### 1. 基本使用
```python
from src.data_collection.web_scraper_collector import WebScraperCollector

# 初始化收集器
collector = WebScraperCollector()

# 收集数据
data = collector.collect_web_data()

# 保存数据
collector.save_to_csv(data)
```

### 2. 自定义配置文件
```python
collector = WebScraperCollector('custom_config.json')
data = collector.collect_web_data()
```

### 3. 集成到主收集器
```python
from src.data_collection import DataCollector

# 通过主收集器使用
data_collector = DataCollector(config)
all_data = data_collector.collect_all_data()
web_data = all_data.get('web_scraper', [])
```

## 输出数据格式

### CSV字段说明
```csv
title,content,date,link,source,source_category,source_type,collected_at
```

- `title`: 文章标题
- `content`: 文章摘要或内容（限制1000字符）
- `date`: 发布日期（原始格式）
- `link`: 文章链接
- `source`: 来源网站名称
- `source_category`: 固定为 "Web Scraping"
- `source_type`: 固定为 "web_scraper"
- `collected_at`: 收集时间（ISO格式）

### 示例数据
```csv
"GPT-4技术解析","本文深入分析了GPT-4的技术架构...","2025-09-03","https://example.com/article/123","机器之心","Web Scraping","web_scraper","2025-09-03T10:30:00+00:00"
```

## 添加新网站

### 1. 配置文件添加
在 `config.json` 的 `target_sites` 数组中添加新网站：

```json
{
  "name": "新网站名称",
  "base_url": "https://example.com",
  "enabled": true,
  "pages": [
    {
      "url": "/ai-news",
      "type": "article_list"
    }
  ],
  "selectors": {
    "article_item": ".news-item",
    "title": "h3 a",
    "link": "a",
    "summary": ".summary",
    "date": ".publish-date"
  }
}
```

### 2. 选择器调试
使用浏览器开发者工具确定正确的CSS选择器：
1. 打开目标网站
2. 右键检查元素
3. 找到文章列表和各元素的class/id
4. 测试CSS选择器的准确性

### 3. 测试新配置
```python
# 测试单个网站
collector = WebScraperCollector()
site_config = {...}  # 新网站配置
data = collector._scrape_site(site_config)
print(f"收集到 {len(data)} 条数据")
```

## 性能优化

### 1. 并发控制
- 默认串行处理避免被封
- 可根据网站承受能力调整延迟

### 2. 缓存机制
- 避免重复爬取相同内容
- 支持断点续传

### 3. 错误处理
- 自动跳过失败的网站
- 详细错误日志记录
- 网络异常自动重试

## 注意事项

### 1. 法律合规
- 遵守网站robots.txt
- 尊重网站服务条款
- 合理控制爬取频率

### 2. 技术限制
- 部分网站可能需要JavaScript渲染
- 反爬虫机制可能需要更复杂的策略
- 网站结构变化需要更新选择器

### 3. 维护建议
- 定期检查网站结构变化
- 监控爬取成功率
- 及时更新选择器配置

## 故障排除

### 常见问题

#### 1. 爬取数据为空
```
检查步骤：
1. 确认网站可访问
2. 验证CSS选择器正确性
3. 检查网站是否需要登录
4. 查看是否触发反爬虫机制
```

#### 2. 请求超时
```
解决方案：
1. 增加timeout值
2. 检查网络连接
3. 尝试不同的User-Agent
4. 考虑使用代理
```

#### 3. 选择器失效
```
修复方法：
1. 检查网站结构是否变化
2. 更新CSS选择器
3. 使用更通用的选择器
4. 添加备选选择器
```

### 调试模式
```python
import logging
logging.basicConfig(level=logging.DEBUG)

collector = WebScraperCollector()
data = collector.collect_web_data()
```

### 日志分析
查看日志文件：`log/web_scraper.log`
- INFO: 正常爬取信息
- WARNING: 可恢复的错误
- ERROR: 严重错误需要处理

## 最佳实践

1. **选择器设计**
   - 使用稳定的class名称
   - 避免过于具体的选择器
   - 提供多个备选选择器

2. **爬取策略**
   - 优先爬取重要网站
   - 避免在高峰时段爬取
   - 合理设置爬取间隔

3. **数据质量**
   - 定期验证爬取结果
   - 过滤无关内容
   - 去重处理

4. **系统监控**
   - 监控爬取成功率
   - 跟踪数据量变化
   - 及时处理异常
