"""
AI报告生成模块
基于收集的数据生成智能报告
"""

import os
import logging
import requests
from typing import Dict, List, Any

class AIReportGenerator:
    """AI报告生成器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.ai_config = config.get('ai_report', {})
        self.logger = logging.getLogger(__name__)
        self.api_key = os.getenv('DEEPSEEK_API_KEY')
        self.api_base = self.ai_config.get('api_base', 'https://api.deepseek.com/v1')
        
    def generate_report(self, data: List[Dict[str, Any]]) -> str:
        """生成报告的主方法"""
        try:
            # 分析数据
            analysis = self.analyze_data(data)
            
            # 使用DeepSeek生成报告内容
            report_content = self.generate_ai_report(analysis)
            
            # 保存报告
            self.save_report(report_content)
            
            return report_content
            
        except Exception as e:
            self.logger.error(f"生成报告时出错: {str(e)}")
            raise
    
    def generate_ai_report(self, analysis: Dict[str, Any]) -> str:
        """使用DeepSeek API生成AI报告"""
        if not self.api_key:
            self.logger.warning("DeepSeek API密钥未配置，使用默认模板")
            return self.create_report_content(analysis)
        
        try:
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            }
            
            prompt = f"""
            基于以下数据分析结果，生成一份专业的AI模型信息报告：
            
            数据记录总数: {analysis['total_records']}
            分析摘要: {analysis['summary']}
            关键洞察: {analysis.get('key_insights', [])}
            
            请生成一份结构清晰、内容详实的Markdown格式报告，包括：
            1. 执行摘要
            2. 数据概览
            3. 关键发现
            4. 趋势分析
            5. 建议和结论
            """
            
            data = {
                "model": self.ai_config.get('model', 'deepseek-chat'),
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": self.ai_config.get('max_tokens', 4000),
                "temperature": self.ai_config.get('temperature', 0.7)
            }
            
            response = requests.post(
                f"{self.api_base}/chat/completions",
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content']
            else:
                self.logger.error(f"DeepSeek API调用失败: {response.status_code}")
                return self.create_report_content(analysis)
                
        except Exception as e:
            self.logger.error(f"调用DeepSeek API时出错: {str(e)}")
            return self.create_report_content(analysis)
    
    def analyze_data(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """分析数据"""
        analysis = {
            "total_records": len(data),
            "summary": "数据分析摘要",
            "key_insights": [],
            "recommendations": []
        }
        return analysis
    
    def create_report_content(self, analysis: Dict[str, Any]) -> str:
        """创建报告内容"""
        report = f"""
# AI模型信息报告

## 概述
本报告基于收集的 {analysis['total_records']} 条数据生成。

## 数据分析摘要
{analysis['summary']}

## 关键洞察
"""
        for insight in analysis.get('key_insights', []):
            report += f"- {insight}\n"
        
        report += "\n## 建议\n"
        for recommendation in analysis.get('recommendations', []):
            report += f"- {recommendation}\n"
        
        return report
    
    def save_report(self, content: str):
        """保存报告"""
        output_dir = self.config.get('paths', {}).get('output_dir', './output')
        os.makedirs(output_dir, exist_ok=True)
        
        filepath = os.path.join(output_dir, "ai_report.md")
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        self.logger.info(f"报告已保存到: {filepath}")
