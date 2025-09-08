"""
AI报告生成器
使用DeepSeek API分析新闻数据并生成结构化报告
"""

import os
import json
import logging
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import requests
import time
import math
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class AIReportGenerator:
    """AI报告生成器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.ai_config = config.get('ai_report', {})
        self.deepseek_config = self.ai_config.get('deepseek', {})
        
        # DeepSeek API配置 - 优先从环境变量读取
        self.api_key = os.getenv('DEEPSEEK_API_KEY') or self.deepseek_config.get('api_key', '')
        api_base = os.getenv('DEEPSEEK_API_BASE') or self.deepseek_config.get('api_url', 'https://api.deepseek.com/v1')
        # 确保API URL正确
        if not api_base.endswith('/chat/completions'):
            if api_base.endswith('/v1'):
                self.api_url = api_base + '/chat/completions'
            else:
                self.api_url = api_base + '/v1/chat/completions'
        else:
            self.api_url = api_base
        self.model = self.deepseek_config.get('model', 'deepseek-chat')
        self.max_tokens = self.deepseek_config.get('max_tokens', 4000)
        self.temperature = self.deepseek_config.get('temperature', 0.1)
        
        # 字符数限制配置
        self.max_chars_per_request = self.deepseek_config.get('max_chars_per_request', 8000)
        self.overlap_chars = self.deepseek_config.get('overlap_chars', 500)  # 分片重叠字符数
        
        self.logger = self._setup_logger()
        
        # 加载提示词
        self.prompt = self._load_analysis_prompt()
    
    def _setup_logger(self) -> logging.Logger:
        """设置日志记录器"""
        logger = logging.getLogger(__name__)
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            # 创建日志目录
            log_dir = self.config.get('paths', {}).get('log_dir', './log')
            os.makedirs(log_dir, exist_ok=True)
            
            # 文件处理器
            file_handler = logging.FileHandler(
                os.path.join(log_dir, 'ai_report_generator.log'),
                encoding='utf-8'
            )
            file_handler.setLevel(logging.INFO)
            
            # 控制台处理器
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            
            # 格式化器
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            
            logger.addHandler(file_handler)
            logger.addHandler(console_handler)
        
        return logger
    
    def _load_analysis_prompt(self) -> str:
        """加载分析提示词"""
        prompt_file = os.path.join(
            os.path.dirname(__file__), 
            'analysis_prompt.md'
        )
        
        try:
            with open(prompt_file, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            self.logger.error(f"提示词文件未找到: {prompt_file}")
            return self._get_default_prompt()
    
    def _get_default_prompt(self) -> str:
        """获取默认提示词"""
        return """
请分析以下新闻数据，从中提取AI行业相关的关键信息。
重点关注：1. 主流大模型最新消息 2. 大模型公司最新消息 3. 大模型领军人物消息 4. 显卡算力相关消息
请以JSON格式输出分析结果。
"""
    
    def load_processed_data(self, target_date: str = None) -> Dict[str, pd.DataFrame]:
        """加载处理后的数据文件"""
        if target_date is None:
            yesterday = datetime.now().date() - timedelta(days=1)
            target_date = yesterday.strftime("%Y%m%d")
        
        # 获取正确的数据目录路径
        data_dir = self.config.get('paths', {}).get('data_dir', './data')
        # 确保使用绝对路径
        if not os.path.isabs(data_dir):
            # 如果是相对路径，基于项目根目录计算
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            data_dir = os.path.join(project_root, data_dir.lstrip('./'))
        
        daily_data_dir = os.path.join(data_dir, target_date)
        
        self.logger.info(f"查找数据目录: {daily_data_dir}")
        
        datasets = {}
        
        # 定义要加载的文件
        files_to_load = {
            'web_scraper': 'processed_web_scraper_data.csv',
            'wechat_rss': 'processed_wechat_rss_data.csv',
            'general_rss': 'processed_general_rss_data.csv'
        }
        
        for source_name, filename in files_to_load.items():
            filepath = os.path.join(daily_data_dir, filename)
            
            if os.path.exists(filepath):
                try:
                    df = pd.read_csv(filepath)
                    datasets[source_name] = df
                    self.logger.info(f"加载 {source_name} 数据成功，共 {len(df)} 条记录")
                except Exception as e:
                    self.logger.error(f"加载 {source_name} 数据失败: {e}")
            else:
                self.logger.warning(f"文件不存在: {filepath}")
        
        return datasets
    
    def prepare_data_for_analysis(self, datasets: Dict[str, pd.DataFrame]) -> List[Dict[str, Any]]:
        """准备用于分析的数据"""
        all_news = []
        
        for source_name, df in datasets.items():
            for _, row in df.iterrows():
                news_item = {
                    'source': source_name,
                    'title': str(row.get('title', '')),
                    'content': str(row.get('content', '')),
                    'link': str(row.get('link', '')),
                    'date': str(row.get('date', '')),
                    'source_category': str(row.get('source_category', ''))
                }
                all_news.append(news_item)
        
        self.logger.info(f"准备分析数据完成，总计 {len(all_news)} 条新闻")
        return all_news
    
    def split_data_for_processing(self, news_data: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
        """将数据分割成适合API处理的块"""
        chunks = []
        current_chunk = []
        current_chars = 0
        
        for news in news_data:
            # 计算当前新闻的字符数
            news_text = f"标题: {news['title']}\n内容: {news['content']}\n"
            news_chars = len(news_text)
            
            # 如果单条新闻超过限制，截断内容
            if news_chars > self.max_chars_per_request:
                truncated_content = news['content'][:self.max_chars_per_request - len(news['title']) - 100]
                news = news.copy()
                news['content'] = truncated_content + "..."
                news_chars = self.max_chars_per_request
            
            # 检查是否需要开始新的块
            if current_chars + news_chars > self.max_chars_per_request and current_chunk:
                chunks.append(current_chunk)
                current_chunk = []
                current_chars = 0
            
            current_chunk.append(news)
            current_chars += news_chars
        
        # 添加最后一个块
        if current_chunk:
            chunks.append(current_chunk)
        
        self.logger.info(f"数据分割完成，共 {len(chunks)} 个处理块")
        return chunks
    
    def call_deepseek_api(self, news_chunk: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """调用DeepSeek API分析新闻块"""
        # 构建分析内容
        content_text = "以下是需要分析的新闻数据：\n\n"
        for i, news in enumerate(news_chunk, 1):
            content_text += f"新闻 {i}:\n"
            content_text += f"标题: {news['title']}\n"
            content_text += f"内容: {news['content']}\n"
            content_text += f"链接: {news.get('link', '')}\n"
            content_text += f"来源: {news.get('source_category', news.get('source', '未知'))}\n"
            content_text += f"发布时间: {news['date']}\n"
            content_text += "-" * 50 + "\n\n"
        
        messages = [
            {
                "role": "system",
                "content": self.prompt
            },
            {
                "role": "user", 
                "content": content_text
            }
        ]
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "stream": False
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            self.logger.info(f"调用DeepSeek API，分析 {len(news_chunk)} 条新闻")
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content']
                
                # 尝试解析JSON响应
                try:
                    return json.loads(content)
                except json.JSONDecodeError:
                    self.logger.warning("API返回内容不是有效的JSON，尝试提取JSON部分")
                    # 尝试从响应中提取JSON部分
                    import re
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        return json.loads(json_match.group())
                    else:
                        self.logger.error("无法从API响应中提取有效JSON")
                        return None
            else:
                self.logger.error(f"API调用失败: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            self.logger.error(f"调用DeepSeek API时出错: {e}")
            return None
    
    def merge_analysis_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """合并多个分析结果"""
        if not results:
            return self._get_empty_report()
        
        # 初始化合并结果
        merged = {
            "analysis_date": datetime.now().strftime("%Y-%m-%d"),
            "data_source": "web_scraper + wechat_rss + general_rss",
            "total_news_count": 0,
            "categories": {
                "主流大模型最新消息": {"count": 0, "summary": "", "key_points": []},
                "大模型公司最新消息": {"count": 0, "summary": "", "key_points": []},
                "大模型领军人物消息": {"count": 0, "summary": "", "key_points": []},
                "显卡算力相关消息": {"count": 0, "summary": "", "key_points": []}
            },
            "overall_trends": [],
            "investment_opportunities": []
        }
        
        # 合并各个结果
        for result in results:
            if not isinstance(result, dict):
                continue
                
            # 累计新闻总数
            merged["total_news_count"] += result.get("total_news_count", 0)
            
            # 合并分类结果
            categories = result.get("categories", {})
            for category_name, category_data in categories.items():
                if category_name in merged["categories"]:
                    merged["categories"][category_name]["count"] += category_data.get("count", 0)
                    merged["categories"][category_name]["key_points"].extend(
                        category_data.get("key_points", [])
                    )
            
            # 合并整体趋势
            trends = result.get("overall_trends", [])
            if isinstance(trends, list):
                merged["overall_trends"].extend(trends)
            
            # 合并投资机会
            opportunities = result.get("investment_opportunities", [])
            if isinstance(opportunities, list):
                merged["investment_opportunities"].extend(opportunities)
        
        # 生成分类总结
        for category_name, category_data in merged["categories"].items():
            if category_data["count"] > 0:
                key_points = category_data["key_points"]
                if key_points:
                    # 生成简单的总结
                    high_impact_count = sum(1 for kp in key_points if kp.get("impact_level") == "high")
                    merged["categories"][category_name]["summary"] = (
                        f"共发现 {category_data['count']} 条相关新闻，"
                        f"其中高影响级别 {high_impact_count} 条。"
                    )
        
        # 去重整体趋势和投资机会
        merged["overall_trends"] = list(set(merged["overall_trends"]))
        merged["investment_opportunities"] = list(set(merged["investment_opportunities"]))
        
        return merged
    
    def _get_empty_report(self) -> Dict[str, Any]:
        """获取空报告模板"""
        return {
            "analysis_date": datetime.now().strftime("%Y-%m-%d"),
            "data_source": "无数据",
            "total_news_count": 0,
            "categories": {
                "主流大模型最新消息": {"count": 0, "summary": "暂无相关新闻", "key_points": []},
                "大模型公司最新消息": {"count": 0, "summary": "暂无相关新闻", "key_points": []},
                "大模型领军人物消息": {"count": 0, "summary": "暂无相关新闻", "key_points": []},
                "显卡算力相关消息": {"count": 0, "summary": "暂无相关新闻", "key_points": []}
            },
            "overall_trends": [],
            "investment_opportunities": []
        }
    
    def save_report(self, report: Dict[str, Any], target_date: str = None) -> str:
        """保存报告到文件"""
        if target_date is None:
            yesterday = datetime.now().date() - timedelta(days=1)
            target_date = yesterday.strftime("%Y%m%d")
        
        data_dir = self.config.get('paths', {}).get('data_dir', './data')
        daily_data_dir = os.path.join(data_dir, target_date)
        os.makedirs(daily_data_dir, exist_ok=True)
        
        # 保存JSON格式报告
        json_filepath = os.path.join(daily_data_dir, f'ai_report_{target_date}.json')
        with open(json_filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"AI报告已保存到: {json_filepath}")
        return json_filepath
    
    def generate_report(self, target_date: str = None) -> Dict[str, Any]:
        """生成完整的AI报告"""
        self.logger.info("开始生成AI报告...")
        
        # 加载数据
        datasets = self.load_processed_data(target_date)
        if not datasets:
            self.logger.warning("没有找到可分析的数据")
            return self._get_empty_report()
        
        # 准备分析数据
        news_data = self.prepare_data_for_analysis(datasets)
        if not news_data:
            self.logger.warning("没有有效的新闻数据")
            return self._get_empty_report()
        
        # 分割数据
        data_chunks = self.split_data_for_processing(news_data)
        
        # 分析每个数据块
        analysis_results = []
        for i, chunk in enumerate(data_chunks, 1):
            self.logger.info(f"分析第 {i}/{len(data_chunks)} 个数据块")
            
            result = self.call_deepseek_api(chunk)
            if result:
                analysis_results.append(result)
                self.logger.info(f"第 {i} 个数据块分析完成")
            else:
                self.logger.warning(f"第 {i} 个数据块分析失败")
            
            # 避免API调用过于频繁
            if i < len(data_chunks):
                time.sleep(1)
        
        # 合并分析结果
        final_report = self.merge_analysis_results(analysis_results)
        
        # 保存报告
        report_path = self.save_report(final_report, target_date)
        
        self.logger.info(f"AI报告生成完成，共分析 {final_report['total_news_count']} 条新闻")
        return final_report


if __name__ == "__main__":
    # 测试代码
    import json
    
    # 加载配置
    config_path = "../../config.json"
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    else:
        # 默认配置
        config = {
            "ai_report": {
                "deepseek": {
                    "api_key": "your-api-key-here",
                    "api_url": "https://api.deepseek.com/v1/chat/completions",
                    "model": "deepseek-chat",
                    "max_tokens": 4000,
                    "temperature": 0.1,
                    "max_chars_per_request": 8000
                }
            },
            "paths": {
                "data_dir": "../../data",
                "log_dir": "../../log"
            }
        }
    
    # 创建生成器并运行
    generator = AIReportGenerator(config)
    report = generator.generate_report()
    
    print("AI报告生成完成！")
    print(f"总新闻数量: {report['total_news_count']}")
    for category, data in report['categories'].items():
        print(f"{category}: {data['count']} 条新闻")
