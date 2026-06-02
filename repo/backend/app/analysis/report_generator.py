from typing import Dict, List, Optional
from datetime import datetime
import markdown


class ReportGenerator:
    def __init__(self):
        self.generated_at = datetime.now()

    def generate_markdown_report(
        self,
        meeting_data: Dict,
        summary: Dict,
        sensor_data: Optional[Dict] = None,
        meeting_id: Optional[str] = None
    ) -> str:
        report_id = meeting_id or f"MEET-{self.generated_at.strftime('%Y%m%d%H%M%S')}"
        
        md_content = f"""# 城市内涝应急排水泵站调度会议纪要

**会议编号**: {report_id}  
**生成时间**: {self.generated_at.strftime('%Y年%m月%d日 %H:%M:%S')}  
**报告类型**: 应急调度行动后报告

---

## 一、会议概况

### 1.1 基本信息
- **会议主题**: 城市内涝应急排水泵站调度
- **会议时间**: {self.generated_at.strftime('%Y年%m月%d日 %H:%M')}
- **参与人员**: 指挥中心值班员、各泵站现场人员、应急救援队伍

### 1.2 会议背景
{summary.get('meeting_summary', '暂无摘要')}

---

## 二、实时监测数据

"""

        if sensor_data:
            md_content += self._format_sensor_data(sensor_data)
        else:
            md_content += "*本次会议未关联传感器数据*\n\n"

        md_content += """---

## 三、会议转写记录

"""

        if meeting_data.get('merged_transcript'):
            md_content += self._format_transcript(meeting_data['merged_transcript'])
        elif meeting_data.get('transcription', {}).get('text'):
            md_content += f"### 完整文本\n\n{meeting_data['transcription']['text']}\n\n"
        else:
            md_content += "*暂无转写记录*\n\n"

        md_content += """---

## 四、关键决策

"""
        md_content += self._format_key_decisions(summary.get('key_decisions', []))

        md_content += """---

## 五、泵站启动序列

"""
        md_content += self._format_pump_sequence(summary.get('pump_activation_sequence', []))

        md_content += """---

## 六、人员疏散建议

"""
        md_content += self._format_evacuation(summary.get('evacuation_recommendations', []))

        md_content += """---

## 七、资源调配方案

"""
        md_content += self._format_resources(summary.get('resource_allocation', []))

        md_content += """---

## 八、后续行动计划

"""
        md_content += self._format_follow_up(summary.get('follow_up_actions', []))

        md_content += """---

## 九、风险评估

"""
        md_content += self._format_risk_assessment(summary.get('risk_assessment', {}))

        md_content += """---

## 十、时间预测

"""
        md_content += self._format_time_estimates(summary.get('time_estimates', {}))

        md_content += """

---

## 十一、附录

### 11.1 报告说明
本报告由系统自动生成，基于会议录音转写和AI智能分析。

### 11.2 联系方式
- **防汛办邮箱**: flood_control@example.com
- **应急指挥中心**: 12345

---

*本报告为自动生成文件，请仔细核对关键信息后执行。*
"""

        return md_content

    def _format_sensor_data(self, sensor_data: Dict) -> str:
        content = "### 2.1 雨量监测\n\n"
        content += "| 监测点 | 降雨量(mm/h) | 状态 |\n"
        content += "|--------|-------------|------|\n"
        
        for station in sensor_data.get('rainfall_stations', []):
            status = "🔴 严重" if station.get('value', 0) > 100 else "🟡 警戒" if station.get('value', 0) > 50 else "🟢 正常"
            content += f"| {station.get('name', '未知')} | {station.get('value', 0)} | {status} |\n"
        
        content += f"\n**平均降雨量**: {sensor_data.get('avg_rainfall', 'N/A')} mm/h\n\n"

        content += "### 2.2 水位监测\n\n"
        content += "| 监测点 | 当前水位(m) | 警戒水位(m) | 状态 |\n"
        content += "|--------|------------|------------|------|\n"
        
        for station in sensor_data.get('water_level_stations', []):
            current = station.get('value', 0)
            warning = station.get('warning_level', 2.0)
            status = "🔴 超警戒" if current > warning else "🟡 接近警戒" if current > warning * 0.8 else "🟢 正常"
            content += f"| {station.get('name', '未知')} | {current} | {warning} | {status} |\n"
        
        content += f"\n**最高水位**: {sensor_data.get('max_water_level', 'N/A')} m\n"
        content += f"**警戒水位**: {sensor_data.get('warning_level', 'N/A')} m\n\n"

        if sensor_data.get('pumping_stations'):
            content += "### 2.3 泵站状态\n\n"
            content += "| 泵站 | 运行状态 | 排水流量(m³/h) |\n"
            content += "|------|---------|---------------|\n"
            for station in sensor_data.get('pumping_stations', []):
                content += f"| {station.get('name', '未知')} | {station.get('status', '未知')} | {station.get('flow_rate', 0)} |\n"
            content += "\n"

        return content

    def _format_transcript(self, transcript: List[Dict]) -> str:
        content = "### 3.1 对话记录\n\n"
        
        current_speaker = None
        for seg in transcript:
            speaker = seg.get('speaker_role', '未知人员')
            time = seg.get('start_time', '00:00')
            text = seg.get('text', '')
            
            if speaker != current_speaker:
                content += f"\n**[{time}] {speaker}**: {text}\n"
                current_speaker = speaker
            else:
                content += f"   {text}\n"
        
        return content

    def _format_key_decisions(self, decisions: List[str]) -> str:
        if not decisions:
            return "*暂无关键决策*\n\n"
        
        content = ""
        for i, decision in enumerate(decisions, 1):
            content += f"{i}. {decision}\n"
        content += "\n"
        return content

    def _format_pump_sequence(self, sequence: List[Dict]) -> str:
        if not sequence:
            return "*暂无泵站调度指令*\n\n"
        
        content = "| 优先级 | 泵站 | 水泵 | 操作 | 原因 |\n"
        content += "|--------|------|------|------|------|\n"
        
        for item in sequence:
            content += f"| {item.get('priority', '-')} | {item.get('station', '-')} | {item.get('pump_number', '-')} | {item.get('action', '-')} | {item.get('reason', '-')} |\n"
        
        content += "\n"
        return content

    def _format_evacuation(self, recommendations: List[Dict]) -> str:
        if not recommendations:
            return "*暂无疏散建议*\n\n"
        
        urgency_map = {"紧急": "🔴 紧急", "高": "🟠 高", "中": "🟡 中", "低": "🟢 低"}
        
        content = "| 区域 | 紧急程度 | 建议行动 | 原因 |\n"
        content += "|------|---------|---------|------|\n"
        
        for item in recommendations:
            urgency = urgency_map.get(item.get('urgency', '低'), item.get('urgency', '低'))
            content += f"| {item.get('area', '-')} | {urgency} | {item.get('action', '-')} | {item.get('reason', '-')} |\n"
        
        content += "\n"
        return content

    def _format_resources(self, resources: List[Dict]) -> str:
        if not resources:
            return "*暂无资源调配方案*\n\n"
        
        priority_map = {"高": "🔴 高", "中": "🟡 中", "低": "🟢 低"}
        
        content = "| 资源类型 | 数量 | 目的地 | 优先级 |\n"
        content += "|---------|------|--------|--------|\n"
        
        for item in resources:
            priority = priority_map.get(item.get('priority', '低'), item.get('priority', '低'))
            content += f"| {item.get('resource', '-')} | {item.get('quantity', '-')} | {item.get('destination', '-')} | {priority} |\n"
        
        content += "\n"
        return content

    def _format_follow_up(self, actions: List[Dict]) -> str:
        if not actions:
            return "*暂无后续行动计划*\n\n"
        
        content = "| 行动项 | 负责方 | 截止时间 |\n"
        content += "|--------|--------|----------|\n"
        
        for item in actions:
            content += f"| {item.get('action', '-')} | {item.get('responsible', '-')} | {item.get('deadline', '-')} |\n"
        
        content += "\n"
        return content

    def _format_risk_assessment(self, assessment: Dict) -> str:
        if not assessment:
            return "*暂无风险评估*\n\n"
        
        level = assessment.get('overall_level', '未知')
        level_map = {"低": "🟢 低", "中": "🟡 中", "高": "🟠 高", "严重": "🔴 严重"}
        
        content = f"### 9.1 总体风险等级\n\n**{level_map.get(level, level)}**\n\n"
        
        content += "### 9.2 主要风险点\n\n"
        risks = assessment.get('key_risks', [])
        if risks:
            for risk in risks:
                content += f"- {risk}\n"
        else:
            content += "*暂无识别的风险点*\n"
        
        content += "\n"
        return content

    def _format_time_estimates(self, estimates: Dict) -> str:
        if not estimates:
            return "*暂无时间预测*\n\n"
        
        content = "| 项目 | 预测 |\n"
        content += "|------|------|\n"
        
        for key, value in estimates.items():
            key_cn = {
                "expected_flood_control_time": "预计排涝完成时间",
                "water_level_drop_forecast": "水位下降预测"
            }.get(key, key)
            content += f"| {key_cn} | {value} |\n"
        
        content += "\n"
        return content

    def markdown_to_html(self, md_content: str) -> str:
        html_template = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>城市内涝应急排水泵站调度会议纪要</title>
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                    line-height: 1.6;
                    max-width: 900px;
                    margin: 0 auto;
                    padding: 20px;
                    color: #333;
                }}
                h1 {{
                    color: #c0392b;
                    border-bottom: 3px solid #c0392b;
                    padding-bottom: 10px;
                }}
                h2 {{
                    color: #2980b9;
                    border-left: 4px solid #2980b9;
                    padding-left: 10px;
                    margin-top: 30px;
                }}
                h3 {{
                    color: #27ae60;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin: 15px 0;
                }}
                th, td {{
                    border: 1px solid #ddd;
                    padding: 12px;
                    text-align: left;
                }}
                th {{
                    background-color: #3498db;
                    color: white;
                }}
                tr:nth-child(even) {{
                    background-color: #f8f9fa;
                }}
                .warning {{
                    background-color: #fff3cd;
                    border-left: 4px solid #ffc107;
                    padding: 10px;
                    margin: 10px 0;
                }}
                .danger {{
                    background-color: #f8d7da;
                    border-left: 4px solid #dc3545;
                    padding: 10px;
                    margin: 10px 0;
                }}
            </style>
        </head>
        <body>
            {markdown.markdown(md_content, extensions=['tables', 'fenced_code'])}
        </body>
        </html>
        """
        return html_template
