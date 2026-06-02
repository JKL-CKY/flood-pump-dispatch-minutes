from typing import Dict, List, Optional, Any
from openai import OpenAI
from app.config import settings
import json


class MeetingSummarizer:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.openai_api_key
        self.client = None
        if self.api_key:
            try:
                self.client = OpenAI(api_key=self.api_key)
            except Exception as e:
                print(f"Warning: Failed to initialize OpenAI client: {e}")

    def _build_prompt(self, transcript_text: str, sensor_data: Optional[Dict] = None) -> str:
        sensor_context = ""
        if sensor_data:
            sensor_context = f"""
当前传感器数据：
- 平均降雨量: {sensor_data.get('avg_rainfall', 'N/A')} mm/h
- 最高水位: {sensor_data.get('max_water_level', 'N/A')} m
- 警戒水位: {sensor_data.get('warning_level', 'N/A')} m
- 涉及泵站: {', '.join(sensor_data.get('pumping_stations', []))}
"""

        prompt = f"""你是一位城市内涝应急处理专家，请分析以下泵站调度会议的转写内容，并生成结构化的摘要报告。

{sensor_context}

会议转写内容：
{transcript_text}

请生成以下格式的JSON摘要：
{{
    "meeting_summary": "会议核心内容的简短摘要（200字以内）",
    "key_decisions": [
        "决策1",
        "决策2"
    ],
    "pump_activation_sequence": [
        {{
            "station": "泵站名称",
            "pump_number": "水泵编号",
            "action": "启动/停止/保持",
            "priority": 1,
            "reason": "启动原因"
        }}
    ],
    "evacuation_recommendations": [
        {{
            "area": "区域名称",
            "urgency": "紧急/高/中/低",
            "action": "建议行动",
            "reason": "原因"
        }}
    ],
    "resource_allocation": [
        {{
            "resource": "资源类型",
            "quantity": "数量",
            "destination": "目的地",
            "priority": "高/中/低"
        }}
    ],
    "follow_up_actions": [
        {{
            "action": "行动项",
            "responsible": "负责方",
            "deadline": "截止时间"
        }}
    ],
    "risk_assessment": {{
        "overall_level": "低/中/高/严重",
        "key_risks": [
            "风险点1",
            "风险点2"
        ]
    }},
    "time_estimates": {{
        "expected_flood_control_time": "预计排涝时间",
        "water_level_drop_forecast": "水位下降预测"
    }}
}}

请确保：
1. 泵站启动序列按优先级排序（1为最高）
2. 人员疏散建议基于实际情况，区分紧急程度
3. 所有建议都要有明确的理由
4. 输出严格为JSON格式，不要有任何其他文字
"""
        return prompt

    def summarize_meeting(
        self,
        transcript_text: str,
        sensor_data: Optional[Dict] = None,
        model: str = "gpt-3.5-turbo-1106"
    ) -> Dict:
        if self.client is None:
            return self._mock_summary(transcript_text, sensor_data)

        try:
            prompt = self._build_prompt(transcript_text, sensor_data)
            
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "你是城市内涝应急处理专家，擅长分析会议内容并生成调度指令。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            content = response.choices[0].message.content
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            result = json.loads(content)
            result["_source"] = "openai"
            return result
        except Exception as e:
            print(f"OpenAI summarization failed: {e}")
            return self._mock_summary(transcript_text, sensor_data)

    def _mock_summary(self, transcript_text: str, sensor_data: Optional[Dict] = None) -> Dict:
        mock_result = {
            "meeting_summary": "本次会议针对城市内涝应急排水进行了调度部署。城东泵站水位超过警戒水位0.5米，已启动1号和2号水泵进行排水。城西区域降雨量达120mm/h，建议启动3号泵站增援。会议同时讨论了低洼地区居民疏散安排。",
            "key_decisions": [
                "城东泵站启动1号和2号水泵，排水流量200立方米/小时",
                "城西区域启动3号泵站进行增援",
                "组织低洼地区居民疏散，设置临时安置点",
                "每5分钟报告一次水位变化情况",
                "协调应急救援队伍前往受影响区域"
            ],
            "pump_activation_sequence": [
                {
                    "station": "城东泵站",
                    "pump_number": "1号、2号",
                    "action": "启动",
                    "priority": 1,
                    "reason": "水位超过警戒水位0.5米，需立即排水"
                },
                {
                    "station": "城西泵站",
                    "pump_number": "3号",
                    "action": "启动",
                    "priority": 2,
                    "reason": "城西区域降雨量达120mm/h，需增援排水"
                }
            ],
            "evacuation_recommendations": [
                {
                    "area": "城东低洼地区",
                    "urgency": "紧急",
                    "action": "立即组织疏散，转移至临时安置点",
                    "reason": "水位持续上涨，存在安全隐患"
                },
                {
                    "area": "城西沿河区域",
                    "urgency": "高",
                    "action": "做好疏散准备，必要时转移",
                    "reason": "降雨量持续增大，河水可能上涨"
                }
            ],
            "resource_allocation": [
                {
                    "resource": "应急救援队伍",
                    "quantity": "2支",
                    "destination": "城东低洼地区",
                    "priority": "高"
                },
                {
                    "resource": "沙袋",
                    "quantity": "5000袋",
                    "destination": "城西沿河区域",
                    "priority": "中"
                },
                {
                    "resource": "移动抽水设备",
                    "quantity": "5台",
                    "destination": "城东泵站",
                    "priority": "高"
                }
            ],
            "follow_up_actions": [
                {
                    "action": "持续监测水位变化，每5分钟报告",
                    "responsible": "各泵站值班员",
                    "deadline": "排涝完成前"
                },
                {
                    "action": "协调安置点物资供应",
                    "responsible": "民政部门",
                    "deadline": "2小时内"
                },
                {
                    "action": "评估道路积水情况，发布交通管制信息",
                    "responsible": "交通部门",
                    "deadline": "1小时内"
                }
            ],
            "risk_assessment": {
                "overall_level": "高",
                "key_risks": [
                    "水位持续上涨可能导致泵站超负荷运行",
                    "低洼地区居民未及时疏散可能造成人员伤亡",
                    "电力供应中断影响排水设备运行",
                    "雨水倒灌可能造成更大范围积水"
                ]
            },
            "time_estimates": {
                "expected_flood_control_time": "预计6-8小时",
                "water_level_drop_forecast": "预计2小时后水位开始明显下降"
            },
            "_source": "mock"
        }

        if sensor_data:
            if sensor_data.get('avg_rainfall', 0) > 150:
                mock_result["risk_assessment"]["overall_level"] = "严重"
            if sensor_data.get('max_water_level', 0) > 3.0:
                mock_result["risk_assessment"]["key_risks"].append("水位已达历史高位，防洪堤压力增大")

        return mock_result
