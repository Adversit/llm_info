#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HTML格式报告生成器
生成包含链接、AI摘要和总结的HTML报告
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)

class HTMLReportGenerator:
    """HTML报告生成器"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化HTML报告生成器
        
        Args:
            config: 配置字典
        """
        self.config = config
        self.output_dir = config.get('ai_report', {}).get('output_dir', './reports')
        
        # 确保输出目录存在
        os.makedirs(self.output_dir, exist_ok=True)
    
    def generate_html_report(self, analysis_result: Dict[str, Any], target_date: str = None) -> str:
        """
        生成HTML格式的报告
        
        Args:
            analysis_result: AI分析结果
            target_date: 目标日期，默认为今天
            
        Returns:
            str: 生成的HTML文件路径
        """
        if target_date is None:
            target_date = datetime.now().strftime('%Y%m%d')
        
        try:
            # 生成HTML内容
            html_content = self._create_html_content(analysis_result, target_date)
            
            # 保存HTML文件
            filename = f"ai_report_{target_date}.html"
            filepath = os.path.join(self.output_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            logger.info(f"HTML报告已生成: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"生成HTML报告失败: {str(e)}")
            raise
    
    def _create_html_content(self, analysis_result: Dict[str, Any], target_date: str) -> str:
        """
        创建HTML内容
        
        Args:
            analysis_result: AI分析结果
            target_date: 目标日期
            
        Returns:
            str: HTML内容
        """
        # 生成总结
        summary = self._generate_summary(analysis_result)
        
        # HTML模板
        html_template = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI行业资讯报告 - {self._format_date(target_date)}</title>
    <style>
        {self._get_css_styles()}
    </style>
</head>
<body>
    <div class="container">
        <header class="report-header">
            <h1>🤖 AI行业资讯报告</h1>
            <div class="report-meta">
                <span class="date">报告日期: {self._format_date(target_date)}</span>
                <span class="generated">生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}</span>
            </div>
        </header>
        
        <section class="summary-section">
            <h2>📊 今日要点总结</h2>
            <div class="summary-content">
                {summary}
            </div>
        </section>
        
        {self._generate_categories_html(analysis_result)}
        
        <footer class="report-footer">
            <p>本报告由AI自动生成，数据来源于多个权威科技媒体</p>
            <p>生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}</p>
        </footer>
    </div>
</body>
</html>"""
        
        return html_template
    
    def _generate_summary(self, analysis_result: Dict[str, Any]) -> str:
        """
        生成报告总结
        
        Args:
            analysis_result: AI分析结果
            
        Returns:
            str: HTML格式的总结
        """
        categories = analysis_result.get('categories', {})
        
        # 统计信息
        total_items = analysis_result.get('total_news_count', 0)
        active_categories = len([cat for cat, data in categories.items() if data.get('count', 0) > 0])
        
        summary_parts = [
            f"<p class='summary-stats'>今日共收集到 <strong>{total_items}</strong> 条AI相关资讯，涵盖 <strong>{active_categories}</strong> 个主要领域。</p>"
        ]
        
        # 为每个有内容的分类生成概述
        for category, cat_data in categories.items():
            count = cat_data.get('count', 0)
            if count > 0:
                # 提取关键信息生成概述
                key_points_desc = self._extract_key_points(cat_data)
                summary_parts.append(
                    f"<div class='category-summary'>"
                    f"<h4>{category} ({count}条)</h4>"
                    f"<p>{key_points_desc}</p>"
                    f"</div>"
                )
        
        return '\n'.join(summary_parts)
    
    def _extract_key_points(self, cat_data: Dict[str, Any]) -> str:
        """
        从分类数据中提取关键点
        
        Args:
            cat_data: 分类数据
            
        Returns:
            str: 关键点描述
        """
        if not cat_data:
            return "暂无相关资讯。"
        
        count = cat_data.get('count', 0)
        key_points = cat_data.get('key_points', [])
        
        if count == 0:
            return "暂无相关资讯。"
        
        if key_points:
            # 统计高影响级别的数量
            high_impact_count = sum(1 for kp in key_points if kp.get('impact_level') == 'high')
            if high_impact_count > 0:
                return f"包含{count}条最新资讯，其中{high_impact_count}条为高影响级别，涵盖行业重要动态。"
            else:
                return f"包含{count}条最新资讯，涵盖行业重要动态。"
        else:
            return f"包含{count}条最新资讯，涵盖行业重要动态。"
    
    def _generate_categories_html(self, analysis_result: Dict[str, Any]) -> str:
        """
        生成分类内容的HTML
        
        Args:
            analysis_result: AI分析结果
            
        Returns:
            str: 分类内容的HTML
        """
        categories = analysis_result.get('categories', {})
        html_parts = []
        
        # 分类图标映射
        category_icons = {
            '主流大模型最新消息': '🚀',
            '大模型公司最新消息': '🏢', 
            '大模型领军人物消息': '👨‍💼',
            '显卡算力相关消息': '💻'
        }
        
        for category, cat_data in categories.items():
            if not cat_data or cat_data.get('count', 0) == 0:
                continue
                
            icon = category_icons.get(category, '📰')
            count = cat_data.get('count', 0)
            summary = cat_data.get('summary', '')
            key_points = cat_data.get('key_points', [])
            
            html_parts.append(f"""
        <section class="category-section">
            <h2>{icon} {category}</h2>
            <div class="news-count">共 {count} 条资讯</div>
            <div class="category-summary-section">
                <h3>📋 分类总结</h3>
                <p>{summary}</p>
            </div>
            <div class="news-list">
                {self._generate_key_points_html(key_points)}
            </div>
        </section>""")
        
        return '\n'.join(html_parts)
    
    def _generate_key_points_html(self, key_points: List[Dict[str, Any]]) -> str:
        """
        生成关键点的HTML
        
        Args:
            key_points: 关键点列表
            
        Returns:
            str: 关键点的HTML
        """
        if not key_points:
            return "<div class='no-content'>暂无相关资讯</div>"
        
        html_items = []
        
        for i, point in enumerate(key_points, 1):
            title = point.get('title', '未知标题')
            summary = point.get('summary', '暂无摘要')
            impact_level = point.get('impact_level', 'medium')
            related_entities = point.get('related_entities', [])
            link = point.get('link', '')  # 获取链接信息
            
            # 影响级别显示
            impact_icons = {
                'high': '🔥 高影响',
                'medium': '📈 中等影响', 
                'low': '📝 一般影响'
            }
            impact_display = impact_icons.get(impact_level, '📝 一般影响')
            
            # 相关实体显示
            entities_html = ""
            if related_entities:
                entities_tags = [f'<span class="entity-tag">{entity}</span>' for entity in related_entities[:5]]
                entities_html = f'<div class="related-entities">相关实体: {" ".join(entities_tags)}</div>'
            
            # 标题处理：如果有链接就添加链接，否则只显示标题
            if link and link.strip() and link != '':
                title_html = f'<a href="{link}" target="_blank" rel="noopener noreferrer">{title}</a>'
            else:
                title_html = title
            
            html_items.append(f"""
                <div class="news-item key-point-item">
                    <div class="news-header">
                        <h3 class="news-title">
                            {title_html}
                        </h3>
                        <div class="news-meta">
                            <span class="impact-level impact-{impact_level}">{impact_display}</span>
                        </div>
                    </div>
                    <div class="ai-summary">
                        <h4>🤖 AI分析摘要:</h4>
                        <div class="summary-content">
                            <p>{summary}</p>
                        </div>
                    </div>
                    {entities_html}
                </div>""")
        
        return '\n'.join(html_items)
    
    def _generate_news_items_html(self, items: List[Dict[str, Any]]) -> str:
        """
        生成新闻条目的HTML
        
        Args:
            items: 新闻条目列表
            
        Returns:
            str: 新闻条目的HTML
        """
        html_items = []
        
        for i, item in enumerate(items, 1):
            title = item.get('title', '未知标题')
            url = item.get('url', '#')
            ai_summary = item.get('ai_summary', '暂无AI分析')
            source = item.get('source', '未知来源')
            date = item.get('date', '未知日期')
            
            # 清理和格式化AI摘要
            formatted_summary = self._format_ai_summary(ai_summary)
            
            html_items.append(f"""
                <div class="news-item">
                    <div class="news-header">
                        <h3 class="news-title">
                            <a href="{url}" target="_blank" rel="noopener noreferrer">
                                {title}
                            </a>
                        </h3>
                        <div class="news-meta">
                            <span class="source">{source}</span>
                            <span class="date">{date}</span>
                        </div>
                    </div>
                    <div class="ai-summary">
                        <h4>🤖 AI分析摘要:</h4>
                        <div class="summary-content">
                            {formatted_summary}
                        </div>
                    </div>
                </div>""")
        
        return '\n'.join(html_items)
    
    def _format_ai_summary(self, summary: str) -> str:
        """
        格式化AI摘要内容
        
        Args:
            summary: 原始摘要
            
        Returns:
            str: 格式化后的摘要
        """
        if not summary or summary.strip() == '':
            return "<p>暂无AI分析内容</p>"
        
        # 简单的格式化处理
        lines = summary.split('\n')
        formatted_lines = []
        
        for line in lines:
            line = line.strip()
            if line:
                # 检查是否是列表项
                if line.startswith('- ') or line.startswith('• '):
                    formatted_lines.append(f"<li>{line[2:]}</li>")
                elif line.startswith('1.') or line.startswith('2.') or line.startswith('3.'):
                    formatted_lines.append(f"<li>{line[3:]}</li>")
                else:
                    # 普通段落
                    if formatted_lines and formatted_lines[-1] == '</ul>':
                        formatted_lines.append(f"<p>{line}</p>")
                    else:
                        formatted_lines.append(f"<p>{line}</p>")
        
        # 处理列表项
        final_content = []
        in_list = False
        
        for line in formatted_lines:
            if line.startswith('<li>'):
                if not in_list:
                    final_content.append('<ul>')
                    in_list = True
                final_content.append(line)
            else:
                if in_list:
                    final_content.append('</ul>')
                    in_list = False
                final_content.append(line)
        
        if in_list:
            final_content.append('</ul>')
        
        return '\n'.join(final_content)
    
    def _format_date(self, date_str: str) -> str:
        """
        格式化日期显示
        
        Args:
            date_str: 日期字符串 (YYYYMMDD)
            
        Returns:
            str: 格式化的日期
        """
        try:
            if len(date_str) == 8:
                year = date_str[:4]
                month = date_str[4:6]
                day = date_str[6:8]
                return f"{year}年{month}月{day}日"
            else:
                return date_str
        except:
            return date_str
    
    def _get_css_styles(self) -> str:
        """
        获取CSS样式
        
        Returns:
            str: CSS样式字符串
        """
        return """
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Helvetica Neue', Helvetica, Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            background-color: #f5f7fa;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: white;
            box-shadow: 0 0 20px rgba(0,0,0,0.1);
        }
        
        .report-header {
            text-align: center;
            padding: 30px 0;
            border-bottom: 3px solid #3498db;
            margin-bottom: 30px;
        }
        
        .report-header h1 {
            font-size: 2.5em;
            color: #2c3e50;
            margin-bottom: 15px;
        }
        
        .report-meta {
            display: flex;
            justify-content: center;
            gap: 30px;
            font-size: 1.1em;
            color: #7f8c8d;
        }
        
        .summary-section {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 25px;
            border-radius: 10px;
            margin-bottom: 30px;
        }
        
        .summary-section h2 {
            margin-bottom: 20px;
            font-size: 1.8em;
        }
        
        .summary-stats {
            font-size: 1.2em;
            margin-bottom: 20px;
            text-align: center;
            background: rgba(255,255,255,0.1);
            padding: 15px;
            border-radius: 8px;
        }
        
        .category-summary {
            background: rgba(255,255,255,0.1);
            padding: 15px;
            margin: 10px 0;
            border-radius: 8px;
            border-left: 4px solid #fff;
        }
        
        .category-summary h4 {
            margin-bottom: 8px;
            font-size: 1.1em;
        }
        
        .category-section {
            margin-bottom: 40px;
            background: white;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        
        .category-section h2 {
            background: #34495e;
            color: white;
            padding: 20px;
            margin: 0;
            font-size: 1.5em;
        }
        
        .news-count {
            background: #ecf0f1;
            padding: 10px 20px;
            color: #7f8c8d;
            font-weight: bold;
        }
        
        .category-summary-section {
            background: #f8f9fa;
            padding: 20px;
            margin: 0 20px 20px 20px;
            border-radius: 8px;
            border-left: 4px solid #3498db;
        }
        
        .category-summary-section h3 {
            margin-bottom: 10px;
            color: #2c3e50;
        }
        
        .news-list {
            padding: 0;
        }
        
        .key-point-item {
            background: #fff;
            border-left: 4px solid #e74c3c;
        }
        
        .impact-level {
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.85em;
            font-weight: bold;
        }
        
        .impact-high {
            background: #e74c3c;
            color: white;
        }
        
        .impact-medium {
            background: #f39c12;
            color: white;
        }
        
        .impact-low {
            background: #95a5a6;
            color: white;
        }
        
        .related-entities {
            margin-top: 15px;
            padding: 10px;
            background: #ecf0f1;
            border-radius: 6px;
        }
        
        .entity-tag {
            display: inline-block;
            background: #3498db;
            color: white;
            padding: 2px 6px;
            margin: 2px;
            border-radius: 3px;
            font-size: 0.8em;
        }
        
        .no-content {
            text-align: center;
            padding: 40px;
            color: #7f8c8d;
            font-style: italic;
        }
        
        .news-list {
            padding: 0;
        }
        
        .news-item {
            border-bottom: 1px solid #ecf0f1;
            padding: 25px;
        }
        
        .news-item:last-child {
            border-bottom: none;
        }
        
        .news-header {
            margin-bottom: 15px;
        }
        
        .news-title {
            margin-bottom: 10px;
        }
        
        .news-title a {
            color: #2980b9;
            text-decoration: none;
            font-size: 1.2em;
            font-weight: 600;
            transition: color 0.3s;
        }
        
        .news-title a:hover {
            color: #3498db;
            text-decoration: underline;
        }
        
        /* 为key-point-item中的标题链接添加特殊样式 */
        .key-point-item .news-title a {
            color: #c0392b;
            font-weight: 700;
        }
        
        .key-point-item .news-title a:hover {
            color: #e74c3c;
            text-shadow: 1px 1px 2px rgba(0,0,0,0.1);
        }
        
        .news-meta {
            display: flex;
            gap: 20px;
            color: #7f8c8d;
            font-size: 0.9em;
        }
        
        .source {
            background: #3498db;
            color: white;
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.8em;
        }
        
        .ai-summary {
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #e74c3c;
        }
        
        .ai-summary h4 {
            color: #e74c3c;
            margin-bottom: 10px;
            font-size: 1em;
        }
        
        .summary-content p {
            margin-bottom: 10px;
            color: #555;
        }
        
        .summary-content ul {
            margin: 10px 0;
            padding-left: 20px;
        }
        
        .summary-content li {
            margin-bottom: 5px;
            color: #555;
        }
        
        .report-footer {
            text-align: center;
            padding: 30px 0;
            border-top: 2px solid #ecf0f1;
            margin-top: 40px;
            color: #7f8c8d;
        }
        
        .report-footer p {
            margin-bottom: 5px;
        }
        
        @media (max-width: 768px) {
            .container {
                padding: 15px;
            }
            
            .report-header h1 {
                font-size: 2em;
            }
            
            .report-meta {
                flex-direction: column;
                gap: 10px;
            }
            
            .news-meta {
                flex-direction: column;
                gap: 10px;
            }
        }
        """

