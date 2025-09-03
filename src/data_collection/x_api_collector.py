"""
X平台API数据收集器
通过X平台API（原Twitter）搜索和收集AI相关信息
"""

import os
import json
import csv
import logging
import requests
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional
import time
from dotenv import load_dotenv


class XAPICollector:
    """X平台API数据收集器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.data_config = config.get('data_collection', {})
        self.x_api_config = self.data_config.get('x_api', {})
        self.logger = logging.getLogger(__name__)
        
        # 加载环境变量
        load_dotenv()
        
        # 从环境变量获取API密钥
        self.bearer_token = os.getenv('X_BEARER_TOKEN') or os.getenv('TWITTER_BEARER_TOKEN')
        
        if not self.bearer_token:
            self.logger.warning("X_BEARER_TOKEN 或 TWITTER_BEARER_TOKEN 未在环境变量中找到")
        
        # 设置请求参数
        self.timeout = self.data_config.get('timeout', 30)
        self.retry_attempts = self.data_config.get('retry_attempts', 3)
        self.max_results = self.x_api_config.get('max_results_per_query', 100)
        
        # API端点
        self.x_base_url = 'https://api.twitter.com/2'
        
        # 搜索关键词 - 针对免费API优化
        self.search_keywords = self.x_api_config.get('search_keywords', [
            "ChatGPT", "GPT-4", "Claude", "Gemini", "人工智能"  # 恢复更多关键词
        ])
    
    def collect_data(self) -> List[Dict[str, Any]]:
        """收集所有X平台数据"""
        all_data = []
        
        if not self.x_api_config.get('enabled', True):
            self.logger.info("X平台API收集功能已禁用")
            return all_data
        
        # 收集X平台数据
        if self.bearer_token:
            x_data = self.collect_x_data()
            all_data.extend(x_data)
        
        self.logger.info(f"总共收集到 {len(all_data)} 条数据")
        return all_data
    
    def collect_x_data(self) -> List[Dict[str, Any]]:
        """收集X平台数据 - 优化免费API使用"""
        all_posts = []
        
        self.logger.info("开始收集X平台数据...")
        self.logger.info("免费API限制：每15分钟50个请求，每月10,000条推文")
        
        # 检查速率限制状态
        rate_limit = self.check_rate_limit_status()
        remaining_requests = int(rate_limit.get('remaining', 0))
        
        if remaining_requests <= 0:
            reset_time = int(rate_limit.get('reset', 0))
            current_time = time.time()
            wait_time = max(0, reset_time - current_time + 60)
            
            if wait_time > 0:
                self.logger.warning(f"API速率限制，需要等待 {wait_time/60:.1f} 分钟")
                if wait_time <= 900:  # 15分钟以内等待
                    time.sleep(wait_time)
                else:
                    self.logger.error("等待时间过长，跳过本次数据收集")
                    return all_posts
        
        # 获取搜索关键词
        keywords = self.config.get('x_api', {}).get('search_keywords', [])
        if not keywords:
            self.logger.warning("没有找到搜索关键词配置")
            return all_posts
        
        # 优化策略：使用组合查询最大化API利用率
        # 将多个关键词组合成单个查询
        combined_query = " OR ".join([f'"{keyword}"' for keyword in keywords])
        self.logger.info(f"使用组合查询策略，关键词: {len(keywords)} 个")
        self.logger.info(f"组合查询: {combined_query}")
        
        posts = self._search_x_posts_combined(combined_query)
        all_posts.extend(posts)
        
        self.logger.info(f"X平台数据收集完成，共获得 {len(all_posts)} 条数据")
        return all_posts
    
    def _search_x_posts(self, query: str) -> List[Dict[str, Any]]:
        """搜索X平台帖子"""
        posts = []
        
        # X平台 API v2搜索端点
        url = f"{self.x_base_url}/tweets/search/recent"
        
        # 设置查询参数
        params = {
            'query': f"{query} lang:zh OR lang:en -is:retweet",
            'max_results': min(self.max_results, 100),  # 免费API最多100条
            'tweet.fields': 'created_at,author_id,public_metrics,context_annotations,lang',
            'expansions': 'author_id',
            'user.fields': 'name,username,verified,public_metrics'
        }
        
        headers = {
            'Authorization': f'Bearer {self.bearer_token}',
            'Content-Type': 'application/json'
        }
        
        for attempt in range(self.retry_attempts):
            try:
                self.logger.info(f"搜索X平台: '{query}' (尝试 {attempt + 1}/{self.retry_attempts})")
                
                response = requests.get(url, headers=headers, params=params, timeout=self.timeout)
                response.raise_for_status()
                
                data = response.json()
                
                if 'data' in data:
                    users = {user['id']: user for user in data.get('includes', {}).get('users', [])}
                    
                    for post in data['data']:
                        author = users.get(post.get('author_id'), {})
                        
                        post_data = {
                            'title': post.get('text', '')[:100] + '...' if len(post.get('text', '')) > 100 else post.get('text', ''),
                            'content': post.get('text', ''),
                            'date': post.get('created_at', ''),
                            'link': f"https://x.com/{author.get('username', 'unknown')}/status/{post.get('id', '')}",
                            'source': 'X Platform',
                            'source_category': 'Social Media',
                            'source_type': 'x_api',
                            'author': author.get('name', ''),
                            'author_username': author.get('username', ''),
                            'author_verified': author.get('verified', False),
                            'metrics': post.get('public_metrics', {}),
                            'language': post.get('lang', ''),
                            'search_keyword': query,
                            'collected_at': datetime.now(timezone.utc).isoformat()
                        }
                        posts.append(post_data)
                
                self.logger.info(f"成功搜索X平台 '{query}': {len(posts)} 条结果")
                break
                
            except requests.RequestException as e:
                self.logger.warning(f"X平台搜索 '{query}' 失败 (尝试 {attempt + 1}): {e}")
                if attempt == self.retry_attempts - 1:
                    self.logger.error(f"多次尝试后仍无法搜索X平台 '{query}'")
                else:
                    # 如果是429错误，等待更长时间
                    if "429" in str(e):
                        wait_time = 60 * (attempt + 1)  # 1分钟、2分钟、3分钟
                        self.logger.info(f"遇到速率限制，等待 {wait_time} 秒后重试...")
                        time.sleep(wait_time)
                    else:
                        time.sleep(2 ** attempt)  # 指数退避
                    
            except Exception as e:
                self.logger.error(f"处理X平台搜索结果时出错: {e}")
                break
        
        return posts
    
    def _search_x_posts_combined(self, combined_query: str) -> List[Dict[str, Any]]:
        """搜索X平台帖子 - 组合查询"""
        posts = []
        
        # X平台 API v2搜索端点
        url = f"{self.x_base_url}/tweets/search/recent"
        
        # 设置查询参数 - 组合查询
        params = {
            'query': f"({combined_query}) lang:zh OR lang:en -is:retweet",
            'max_results': min(self.max_results, 100),
            'tweet.fields': 'created_at,author_id,public_metrics,context_annotations,lang',
            'expansions': 'author_id',
            'user.fields': 'name,username,verified,public_metrics'
        }
        
        headers = {
            'Authorization': f'Bearer {self.bearer_token}',
            'Content-Type': 'application/json'
        }
        
        for attempt in range(self.retry_attempts):
            try:
                self.logger.info(f"搜索X平台组合查询 (尝试 {attempt + 1}/{self.retry_attempts})")
                
                response = requests.get(url, headers=headers, params=params, timeout=self.timeout)
                response.raise_for_status()
                
                data = response.json()
                
                if 'data' in data:
                    users = {user['id']: user for user in data.get('includes', {}).get('users', [])}
                    
                    for post in data['data']:
                        author = users.get(post.get('author_id'), {})
                        
                        post_data = {
                            'title': post.get('text', '')[:100] + '...' if len(post.get('text', '')) > 100 else post.get('text', ''),
                            'content': post.get('text', ''),
                            'date': post.get('created_at', ''),
                            'link': f"https://x.com/{author.get('username', 'unknown')}/status/{post.get('id', '')}",
                            'source': 'X Platform',
                            'source_category': 'Social Media',
                            'source_type': 'x_api',
                            'author': author.get('name', ''),
                            'author_username': author.get('username', ''),
                            'author_verified': author.get('verified', False),
                            'metrics': post.get('public_metrics', {}),
                            'language': post.get('lang', ''),
                            'search_keyword': 'combined_query',
                            'collected_at': datetime.now(timezone.utc).isoformat()
                        }
                        posts.append(post_data)
                
                self.logger.info(f"成功搜索X平台组合查询: {len(posts)} 条结果")
                break
                
            except requests.RequestException as e:
                self.logger.warning(f"X平台组合查询失败 (尝试 {attempt + 1}): {e}")
                if attempt == self.retry_attempts - 1:
                    self.logger.error(f"多次尝试后仍无法执行X平台组合查询")
                else:
                    # 如果是429错误，等待更长时间
                    if "429" in str(e):
                        wait_time = 60 * (attempt + 1)
                        self.logger.info(f"遇到速率限制，等待 {wait_time} 秒后重试...")
                        time.sleep(wait_time)
                    else:
                        time.sleep(2 ** attempt)
                        
            except Exception as e:
                self.logger.error(f"处理X平台组合查询结果时出错: {e}")
                break
        
        return posts
    
    def collect_by_keyword(self, keyword: str) -> List[Dict[str, Any]]:
        """按关键词收集数据"""
        all_data = []
        
        if self.bearer_token:
            posts = self._search_x_posts(keyword)
            all_data.extend(posts)
        
        return all_data
    
    def collect_single_keyword(self, keyword: str) -> List[Dict[str, Any]]:
        """搜索单个关键词 - 适用于免费API"""
        self.logger.info(f"开始搜索单个关键词: '{keyword}'")
        
        # 先检查速率限制
        rate_limit = self.check_rate_limit_status()
        if rate_limit.get('remaining') == '0' or rate_limit.get('status_code') == 429:
            reset_time = int(rate_limit.get('reset', 0))
            current_time = time.time()
            wait_time = max(0, reset_time - current_time + 60)
            
            if wait_time > 0:
                import datetime
                reset_datetime = datetime.datetime.fromtimestamp(reset_time)
                self.logger.info(f"API速率限制已用完，需要等待到 {reset_datetime} 后才能继续")
                return []
        
        posts = self._search_x_posts(keyword)
        return posts
    
    def check_rate_limit_status(self) -> Dict[str, Any]:
        """检查API速率限制状态"""
        if not self.bearer_token:
            return {'available': False, 'error': 'No bearer token'}
        
        url = f"{self.x_base_url}/tweets/search/recent"
        headers = {
            'Authorization': f'Bearer {self.bearer_token}',
            'Content-Type': 'application/json'
        }
        
        # 发送一个最小的请求来检查状态
        params = {
            'query': 'test',
            'max_results': 10
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=self.timeout)
            
            # 获取速率限制信息
            rate_limit_info = {
                'limit': response.headers.get('x-rate-limit-limit'),
                'remaining': response.headers.get('x-rate-limit-remaining'),
                'reset': response.headers.get('x-rate-limit-reset'),
                'status_code': response.status_code
            }
            
            if response.status_code == 429:
                rate_limit_info['error'] = 'Rate limit exceeded'
            elif response.status_code == 200:
                rate_limit_info['available'] = True
            else:
                rate_limit_info['error'] = f'HTTP {response.status_code}'
                
            return rate_limit_info
            
        except Exception as e:
            return {'available': False, 'error': str(e)}
    
    def save_to_csv(self, data: List[Dict[str, Any]], filename: str = None) -> str:
        """保存数据到CSV文件"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"x_api_data_{timestamp}.csv"
        
        # 获取昨天的日期
        yesterday = datetime.now().date() - timedelta(days=1)
        yesterday_str = yesterday.strftime("%Y%m%d")
        
        data_dir = self.config.get('paths', {}).get('data_dir', './data')
        # 在data目录下创建昨天日期的子目录
        daily_data_dir = os.path.join(data_dir, yesterday_str)
        os.makedirs(daily_data_dir, exist_ok=True)
        filepath = os.path.join(daily_data_dir, filename)
        
        if not data:
            self.logger.warning("没有数据可保存")
            return filepath
        
        # 定义CSV字段
        fieldnames = [
            'title', 'content', 'date', 'link', 'source', 
            'source_category', 'source_type', 'author', 'search_keyword', 'collected_at'
        ]
        
        # 添加额外字段（如果存在）
        if data:
            all_keys = set()
            for item in data:
                all_keys.update(item.keys())
            
            extra_fields = all_keys - set(fieldnames)
            fieldnames.extend(sorted(extra_fields))
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(data)
            
            self.logger.info(f"数据已保存到CSV文件: {filepath}")
            return filepath
            
        except Exception as e:
            self.logger.error(f"保存CSV文件时出错: {e}")
            raise
    
    def get_api_status(self) -> Dict[str, Any]:
        """获取API状态信息"""
        status = {
            'x_api_available': bool(self.bearer_token),
            'search_keywords': self.search_keywords,
            'max_results': self.max_results,
            'timeout': self.timeout,
            'retry_attempts': self.retry_attempts
        }
        
        return status


if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 加载配置
    try:
        config_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config.json')
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except FileNotFoundError:
        print("配置文件未找到，使用默认配置")
        config = {
            "data_collection": {
                "x_api": {
                    "enabled": True,
                    "max_results_per_query": 50,
                    "search_keywords": [
                        "ChatGPT", "GPT-4", "Claude", "Gemini", "LLaMA"
                    ]
                },
                "timeout": 30,
                "retry_attempts": 3
            },
            "paths": {
                "data_dir": "./data"
            }
        }
    
    # 创建收集器
    collector = XAPICollector(config)
    
    # 获取API状态
    status = collector.get_api_status()
    print(f"API状态:")
    print(f"  X平台 API: {'可用' if status['x_api_available'] else '不可用'}")
    print(f"  搜索关键词: {', '.join(status['search_keywords'])}")
    
    # 收集数据
    if status['x_api_available']:
        print("\n检查API速率限制状态...")
        rate_limit = collector.check_rate_limit_status()
        print(f"速率限制状态: {rate_limit}")
        
        if rate_limit.get('status_code') == 429:
            reset_time = int(rate_limit.get('reset', 0))
            import datetime
            reset_datetime = datetime.datetime.fromtimestamp(reset_time)
            print(f"\n免费API速率限制提示:")
            print(f"  剩余请求次数: {rate_limit.get('remaining', '0')}")
            print(f"  重置时间: {reset_datetime}")
            print(f"  建议等待到重置时间后再运行程序")
            print(f"\n对于免费API用户，建议:")
            print(f"  1. 每15分钟只运行一次程序")
            print(f"  2. 在配置中只保留1个最重要的关键词")
            print(f"  3. 将max_results_per_query设置为10或更小")
        else:
            print(f"  剩余请求次数: {rate_limit.get('remaining', 'unknown')}")
            
            # 使用单关键词搜索，适合免费API
            print("\n开始收集X平台数据（免费API模式）...")
            data = collector.collect_single_keyword("ChatGPT")
            
            # 保存数据
            if data:
                filepath = collector.save_to_csv(data)
                print(f"成功收集 {len(data)} 条数据，数据已保存到: {filepath}")
                
                # 统计各源数据数量
                from collections import Counter
                source_counts = Counter([item['source'] for item in data])
                print("\n各源数据数量:")
                for source, count in source_counts.items():
                    print(f"  {source}: {count} 条")
            else:
                print("没有收集到数据")
    else:
        print("API密钥未配置，无法收集数据")
        print("请在.env文件中设置 X_BEARER_TOKEN 或 TWITTER_BEARER_TOKEN")
