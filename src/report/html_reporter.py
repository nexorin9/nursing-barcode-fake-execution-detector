"""HTML 可视化报告生成器 - 输出可交互的 HTML 页面"""
import os
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
from collections import defaultdict

try:
    from jinja2 import Environment, FileSystemLoader, Template
    HAS_JINJA2 = True
except ImportError:
    HAS_JINJA2 = False

from models import FakeExecutionAlert, Severity, AlertType


class HTMLFakeExecutionReport:
    """HTML 报告生成器"""

    def __init__(self, template_dir: str = "templates"):
        """初始化 HTML 报告生成器

        Args:
            template_dir: 模板目录
        """
        self.template_dir = template_dir
        self.env = None
        if HAS_JINJA2 and os.path.exists(template_dir):
            try:
                self.env = Environment(loader=FileSystemLoader(template_dir))
            except Exception:
                self.env = None

    def _get_severity_label(self, severity: Severity) -> str:
        """获取严重程度标签"""
        labels = {
            Severity.LOW: "低风险",
            Severity.MEDIUM: "中风险",
            Severity.HIGH: "高风险",
            Severity.CRITICAL: "紧急"
        }
        return labels.get(severity, "未知")

    def _get_alert_type_label(self, alert_type: AlertType) -> str:
        """获取警报类型标签"""
        labels = {
            AlertType.IMPOSSIBLE_SPEED: "执行间隔异常短",
            AlertType.BATCH_SCAN: "批量扫码",
            AlertType.SUSPICIOUS_PATTERN: "可疑模式"
        }
        return labels.get(alert_type, "未知")

    def _get_severity_color(self, severity: Severity) -> str:
        """获取严重程度对应的颜色"""
        colors = {
            Severity.LOW: "#28a745",
            Severity.MEDIUM: "#ffc107",
            Severity.HIGH: "#fd7e14",
            Severity.CRITICAL: "#dc3545"
        }
        return colors.get(severity, "#6c757d")

    def generate_report(
        self,
        alerts: List[FakeExecutionAlert],
        dept_stats: Dict,
        output_path: str = "report_output/report.html"
    ) -> str:
        """生成 HTML 报告

        Args:
            alerts: 警报列表
            dept_stats: 科室统计数据
            output_path: 输出路径

        Returns:
            报告文件路径
        """
        # 确保输出目录存在
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # 计算统计数据
        total_alerts = len(alerts)
        critical_count = sum(1 for a in alerts if a.severity == Severity.CRITICAL)
        high_count = sum(1 for a in alerts if a.severity == Severity.HIGH)
        medium_count = sum(1 for a in alerts if a.severity == Severity.MEDIUM)
        low_count = sum(1 for a in alerts if a.severity == Severity.LOW)

        # 按科室统计
        dept_alerts = defaultdict(list)
        for alert in alerts:
            dept_alerts[alert.dept_name].append(alert)

        # 按严重程度排序的警报
        severity_order = {Severity.LOW: 0, Severity.MEDIUM: 1, Severity.HIGH: 2, Severity.CRITICAL: 3}
        sorted_alerts = sorted(alerts, key=lambda a: severity_order.get(a.severity, 0), reverse=True)

        # 生成 HTML
        html_content = self._generate_html(
            total_alerts=total_alerts,
            critical_count=critical_count,
            high_count=high_count,
            medium_count=medium_count,
            low_count=low_count,
            dept_stats=dept_stats,
            dept_alerts=dict(dept_alerts),
            alerts=sorted_alerts
        )

        # 写入文件
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return str(output_file)

    def _generate_html(
        self,
        total_alerts: int,
        critical_count: int,
        high_count: int,
        medium_count: int,
        low_count: int,
        dept_stats: Dict,
        dept_alerts: Dict,
        alerts: List[FakeExecutionAlert]
    ) -> str:
        """生成 HTML 内容"""
        # 内嵌 CSS 和 JS，避免外部依赖
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>护理条码执行闭环假执行检测报告</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; background: #f5f5f5; padding: 20px; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 10px; margin-bottom: 20px; }}
        .header h1 {{ font-size: 24px; margin-bottom: 10px; }}
        .header .subtitle {{ opacity: 0.9; font-size: 14px; }}
        .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 20px; }}
        .stat-card {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); text-align: center; }}
        .stat-card .number {{ font-size: 36px; font-weight: bold; }}
        .stat-card .label {{ color: #666; font-size: 14px; margin-top: 5px; }}
        .stat-card.critical {{ border-left: 4px solid #dc3545; }}
        .stat-card.critical .number {{ color: #dc3545; }}
        .stat-card.high {{ border-left: 4px solid #fd7e14; }}
        .stat-card.high .number {{ color: #fd7e14; }}
        .stat-card.medium {{ border-left: 4px solid #ffc107; }}
        .stat-card.medium .number {{ color: #ffc107; }}
        .stat-card.total {{ border-left: 4px solid #667eea; }}
        .stat-card.total .number {{ color: #667eea; }}
        .content-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
        @media (max-width: 768px) {{ .content-grid {{ grid-template-columns: 1fr; }} }}
        .card {{ background: white; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); padding: 20px; margin-bottom: 20px; }}
        .card h2 {{ font-size: 18px; color: #333; border-bottom: 2px solid #667eea; padding-bottom: 10px; margin-bottom: 15px; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #eee; }}
        th {{ background: #f8f9fa; font-weight: 600; color: #333; }}
        tr:hover {{ background: #f8f9fa; }}
        .severity-badge {{ display: inline-block; padding: 4px 8px; border-radius: 4px; font-size: 12px; color: white; }}
        .severity-critical {{ background: #dc3545; }}
        .severity-high {{ background: #fd7e14; }}
        .severity-medium {{ background: #ffc107; color: #333; }}
        .severity-low {{ background: #28a745; }}
        .heatmap {{ display: grid; gap: 5px; }}
        .heatmap-cell {{ padding: 15px; border-radius: 5px; text-align: center; color: white; font-weight: bold; }}
        .dept-item {{ display: flex; justify-content: space-between; align-items: center; padding: 10px; border-bottom: 1px solid #eee; }}
        .dept-item:last-child {{ border-bottom: none; }}
        .dept-name {{ font-weight: 500; }}
        .dept-count {{ background: #667eea; color: white; padding: 2px 10px; border-radius: 10px; font-size: 12px; }}
        .alert-detail {{ background: #f8f9fa; padding: 10px; border-radius: 5px; margin-top: 5px; font-size: 13px; color: #666; }}
        .footer {{ text-align: center; color: #999; font-size: 12px; margin-top: 30px; padding: 20px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>护理条码执行闭环假执行检测报告</h1>
            <div class="subtitle">生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
        </div>

        <div class="stats-grid">
            <div class="stat-card total">
                <div class="number">{total_alerts}</div>
                <div class="label">总警报数</div>
            </div>
            <div class="stat-card critical">
                <div class="number">{critical_count}</div>
                <div class="label">紧急</div>
            </div>
            <div class="stat-card high">
                <div class="number">{high_count}</div>
                <div class="label">高风险</div>
            </div>
            <div class="stat-card medium">
                <div class="number">{medium_count}</div>
                <div class="label">中风险</div>
            </div>
        </div>

        <div class="content-grid">
            <div class="card">
                <h2>科室风险排名</h2>
                <div class="heatmap">
"""

        # 添加科室风险热力图
        sorted_depts = sorted(dept_stats.items(), key=lambda x: x[1].get("risk_index", 0), reverse=True)
        for dept_name, stats in sorted_depts[:10]:
            risk_index = stats.get("risk_index", 0)
            count = stats.get("count", 0)
            max_severity = stats.get("max_severity", Severity.LOW)
            color = self._get_severity_color(max_severity)

            # 风险指数映射到颜色的深浅
            heat_value = min(int(risk_index * 30), 100)
            html += f"""
                    <div class="heatmap-cell" style="background: linear-gradient(135deg, {color} {heat_value}%, {color}88 {heat_value}%);">
                        <div>{dept_name}</div>
                        <div style="font-size: 12px; opacity: 0.9;">{count}次 | 指数 {risk_index:.1f}</div>
                    </div>"""

        html += """
                </div>
            </div>

            <div class="card">
                <h2>科室详情</h2>
"""

        # 科室列表
        for dept_name, stats in sorted_depts[:10]:
            count = stats.get("count", 0)
            nurse_count = stats.get("nurse_count", 0)
            risk_index = stats.get("risk_index", 0)
            html += f"""
                <div class="dept-item">
                    <div>
                        <div class="dept-name">{dept_name}</div>
                        <div style="font-size: 12px; color: #666;">{nurse_count}名护士 | 风险指数 {risk_index:.2f}</div>
                    </div>
                    <div class="dept-count">{count}次</div>
                </div>"""

        html += """
            </div>
        </div>

        <div class="card">
            <h2>警报详情</h2>
            <table>
                <thead>
                    <tr>
                        <th>护士ID</th>
                        <th>科室</th>
                        <th>类型</th>
                        <th>严重程度</th>
                        <th>详情</th>
                    </tr>
                </thead>
                <tbody>
"""

        # 警报详情表
        for alert in alerts[:50]:  # 限制显示50条
            severity_class = f"severity-{alert.severity.value}"
            severity_label = self._get_severity_label(alert.severity)
            alert_type_label = self._get_alert_type_label(alert.alert_type)
            html += f"""
                    <tr>
                        <td><strong>{alert.nurse_id}</strong></td>
                        <td>{alert.dept_name}</td>
                        <td>{alert_type_label}</td>
                        <td><span class="severity-badge {severity_class}">{severity_label}</span></td>
                        <td><div class="alert-detail">{alert.details}</div></td>
                    </tr>"""

        html += """
                </tbody>
            </table>
"""

        if len(alerts) > 50:
            html += f"<p style='color: #666; text-align: center; padding: 10px;'>显示前50条，共 {len(alerts)} 条</p>"

        html += """
        </div>

        <div class="footer">
            <p>护理条码执行闭环假执行检测引擎 | 仅供内部使用</p>
        </div>
    </div>
</body>
</html>"""

        return html

    def render_template(self, template_name: str, context: dict) -> str:
        """使用 Jinja2 模板渲染（如果可用）

        Args:
            template_name: 模板名称
            context: 上下文数据

        Returns:
            渲染后的 HTML
        """
        if not self.env:
            raise ValueError("Jinja2 not available or template directory not found")

        template = self.env.get_template(template_name)
        return template.render(**context)


def generate_html_report(
    alerts: List[FakeExecutionAlert],
    dept_stats: Dict,
    output_path: str = "report_output/report.html"
) -> str:
    """生成 HTML 报告的便捷函数

    Args:
        alerts: 警报列表
        dept_stats: 科室统计数据
        output_path: 输出路径

    Returns:
        报告文件路径
    """
    generator = HTMLFakeExecutionReport()
    return generator.generate_report(alerts, dept_stats, output_path)


if __name__ == "__main__":
    # 简单测试
    from models import FakeExecutionAlert, AlertType, Severity
    from collections import defaultdict

    print("Testing HTML Report Generator...")

    # 创建测试警报
    test_alerts = [
        FakeExecutionAlert(
            nurse_id="N001",
            dept_name="心内科",
            alert_type=AlertType.IMPOSSIBLE_SPEED,
            severity=Severity.CRITICAL,
            evidence={"exec_per_minute": 30.0},
            details="执行间隔异常短：平均5秒"
        ),
        FakeExecutionAlert(
            nurse_id="N002",
            dept_name="急诊科",
            alert_type=AlertType.BATCH_SCAN,
            severity=Severity.HIGH,
            evidence={"exec_per_minute": 50.0},
            details="批量扫码：在10分钟内执行了65条医嘱"
        ),
    ]

    # 科室统计
    dept_stats = {
        "心内科": {"count": 1, "risk_index": 3.4, "max_severity": Severity.CRITICAL, "nurse_count": 1},
        "急诊科": {"count": 1, "risk_index": 2.8, "max_severity": Severity.HIGH, "nurse_count": 1},
    }

    # 生成报告
    import tempfile
    import os

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "test_report.html")
        generator = HTMLFakeExecutionReport()
        report_path = generator.generate_report(test_alerts, dept_stats, output_path)

        print(f"Report generated: {report_path}")

        # 验证文件存在
        assert os.path.exists(report_path), "Report file not created"

        # 读取内容验证
        with open(report_path, 'r', encoding='utf-8') as f:
            content = f.read()

        assert "护理条码执行闭环假执行检测报告" in content
        assert "心内科" in content
        assert "急诊科" in content

    print("HTML Report Generator test completed!")