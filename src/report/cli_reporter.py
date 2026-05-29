"""CLI 报告生成器 - Rich 彩色输出"""
from typing import List, Dict, Optional
from collections import defaultdict

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    from rich import print as rprint
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

from models import FakeExecutionAlert, Severity, AlertType


class FakeExecutionCLIReport:
    """CLI 报告生成器"""

    def __init__(self, use_color: bool = True):
        """初始化 CLI 报告生成器

        Args:
            use_color: 是否使用彩色输出
        """
        self.use_color = use_color and HAS_RICH
        self.console = Console(color_system="auto") if HAS_RICH else None

    def _get_severity_color(self, severity: Severity) -> str:
        """获取严重程度对应的颜色"""
        color_map = {
            Severity.LOW: "green",
            Severity.MEDIUM: "yellow",
            Severity.HIGH: "orange",
            Severity.CRITICAL: "red"
        }
        return color_map.get(severity, "white")

    def _get_severity_text(self, severity: Severity) -> str:
        """获取严重程度文本"""
        text_map = {
            Severity.LOW: "低风险",
            Severity.MEDIUM: "中风险",
            Severity.HIGH: "高风险",
            Severity.CRITICAL: "紧急"
        }
        return text_map.get(severity, "未知")

    def _get_alert_type_text(self, alert_type: AlertType) -> str:
        """获取警报类型文本"""
        text_map = {
            AlertType.IMPOSSIBLE_SPEED: "执行间隔异常短",
            AlertType.BATCH_SCAN: "批量扫码",
            AlertType.SUSPICIOUS_PATTERN: "可疑模式"
        }
        return text_map.get(alert_type, "未知")

    def generate_summary_report(self, alerts: List[FakeExecutionAlert]) -> str:
        """生成总览报告

        Args:
            alerts: 警报列表

        Returns:
            报告文本
        """
        if not self.use_color or not self.console:
            return self._generate_summary_text(alerts)

        # 统计各科室警报数
        dept_stats = self._compute_dept_stats(alerts)

        # 创建表格
        table = Table(title="科室假执行风险排名")
        table.add_column("排名", justify="right", style="cyan")
        table.add_column("科室", justify="left")
        table.add_column("假执行次数", justify="right", style="magenta")
        table.add_column("风险等级", justify="center")

        # 按风险排序
        sorted_depts = sorted(dept_stats.items(), key=lambda x: x[1]["count"], reverse=True)

        for rank, (dept_name, stats) in enumerate(sorted_depts, 1):
            severity = stats["max_severity"]
            color = self._get_severity_color(severity)
            severity_text = self._get_severity_text(severity)

            table.add_row(
                str(rank),
                dept_name,
                str(stats["count"]),
                f"[{color}]{severity_text}[/{color}]"
            )

        # 输出
        self.console.print(table)

        # 输出概览统计
        total_alerts = len(alerts)
        critical_count = sum(1 for a in alerts if a.severity == Severity.CRITICAL)
        high_count = sum(1 for a in alerts if a.severity == Severity.HIGH)

        summary_panel = Panel(
            f"[bold]总警报数:[/bold] {total_alerts}\n"
            f"[bold red]紧急:[/bold red] {critical_count}  |  "
            f"[bold orange1]高风险:[/bold orange1] {high_count}",
            title="概览",
            border_style="blue"
        )
        self.console.print(summary_panel)

        return ""

    def _generate_summary_text(self, alerts: List[FakeExecutionAlert]) -> str:
        """生成纯文本总览报告（无 Rich）"""
        lines = []
        lines.append("=" * 60)
        lines.append("科室假执行风险排名")
        lines.append("=" * 60)

        # 统计各科室警报数
        dept_stats = self._compute_dept_stats(alerts)
        sorted_depts = sorted(dept_stats.items(), key=lambda x: x[1]["count"], reverse=True)

        for rank, (dept_name, stats) in enumerate(sorted_depts, 1):
            severity_text = self._get_severity_text(stats["max_severity"])
            lines.append(f"{rank:2d}. {dept_name:<10s} {stats['count']:3d}次  {severity_text}")

        lines.append("-" * 60)
        total = len(alerts)
        lines.append(f"总计: {total} 条警报")

        return "\n".join(lines)

    def _compute_dept_stats(self, alerts: List[FakeExecutionAlert]) -> Dict:
        """计算科室统计"""
        dept_data = defaultdict(lambda: {"count": 0, "max_severity": Severity.LOW})

        for alert in alerts:
            dept_data[alert.dept_name]["count"] += 1
            # 更新最高严重程度
            current_max = dept_data[alert.dept_name]["max_severity"]
            severity_order = [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL]
            if severity_order.index(alert.severity) > severity_order.index(current_max):
                dept_data[alert.dept_name]["max_severity"] = alert.severity

        return dict(dept_data)

    def generate_nurse_detail_report(
        self,
        nurse_id: str,
        alerts: List[FakeExecutionAlert]
    ) -> str:
        """生成单个护士详情报告

        Args:
            nurse_id: 护士ID
            alerts: 该护士的警报列表

        Returns:
            报告文本
        """
        nurse_alerts = [a for a in alerts if a.nurse_id == nurse_id]

        if not nurse_alerts:
            return f"护士 {nurse_id} 没有发现假执行警报"

        if not self.use_color or not self.console:
            return self._generate_nurse_detail_text(nurse_id, nurse_alerts)

        # 标题
        self.console.print(f"\n[bold cyan]护士 {nurse_id} 详情报告[/bold cyan]")
        self.console.print(f"科室: {nurse_alerts[0].dept_name}")
        self.console.print(f"警报数量: {len(nurse_alerts)}")
        self.console.print("-" * 50)

        # 创建警报列表
        for i, alert in enumerate(nurse_alerts, 1):
            severity_color = self._get_severity_color(alert.severity)
            severity_text = self._get_severity_text(alert.severity)
            alert_type_text = self._get_alert_type_text(alert.alert_type)

            self.console.print(f"\n[bold]{i}. [{severity_color}]{severity_text}[/{severity_color}] - {alert_type_text}[/bold]")
            self.console.print(f"   详情: {alert.details}")

        return ""

    def _generate_nurse_detail_text(
        self,
        nurse_id: str,
        alerts: List[FakeExecutionAlert]
    ) -> str:
        """生成纯文本护士详情报告"""
        lines = []
        lines.append("=" * 60)
        lines.append(f"护士 {nurse_id} 详情报告")
        lines.append("=" * 60)
        lines.append(f"科室: {alerts[0].dept_name}")
        lines.append(f"警报数量: {len(alerts)}")
        lines.append("-" * 60)

        for i, alert in enumerate(alerts, 1):
            severity_text = self._get_severity_text(alert.severity)
            alert_type_text = self._get_alert_type_text(alert.alert_type)
            lines.append(f"\n{i}. {severity_text} - {alert_type_text}")
            lines.append(f"   详情: {alert.details}")

        return "\n".join(lines)

    def print_alert_table(self, alerts: List[FakeExecutionAlert]) -> str:
        """输出警报汇总表

        Args:
            alerts: 警报列表

        Returns:
            报告文本
        """
        if not alerts:
            return "没有发现假执行警报"

        if not self.use_color or not self.console:
            return self._print_alert_table_text(alerts)

        # 创建表格
        table = Table(title="假执行警报详情")
        table.add_column("护士ID", style="cyan")
        table.add_column("科室", style="green")
        table.add_column("类型", style="yellow")
        table.add_column("严重程度", style="bold")
        table.add_column("证据", style="dim")

        severity_order = {Severity.LOW: 0, Severity.MEDIUM: 1, Severity.HIGH: 2, Severity.CRITICAL: 3}

        # 按严重程度排序
        sorted_alerts = sorted(alerts, key=lambda a: severity_order.get(a.severity, 0), reverse=True)

        for alert in sorted_alerts:
            severity_color = self._get_severity_color(alert.severity)
            severity_text = self._get_severity_text(alert.severity)
            alert_type_text = self._get_alert_type_text(alert.alert_type)

            # 简化证据显示
            evidence = f"速率:{alert.evidence.get('exec_per_minute', 0):.1f}/分" if isinstance(alert.evidence, dict) else ""

            table.add_row(
                alert.nurse_id,
                alert.dept_name,
                alert_type_text,
                f"[{severity_color}]{severity_text}[/{severity_color}]",
                evidence
            )

        self.console.print(table)
        return ""

    def _print_alert_table_text(self, alerts: List[FakeExecutionAlert]) -> str:
        """生成纯文本警报表"""
        lines = []
        lines.append("=" * 80)
        lines.append("假执行警报详情")
        lines.append("=" * 80)
        lines.append(f"{'护士ID':<10s} {'科室':<10s} {'类型':<15s} {'严重程度':<10s}")
        lines.append("-" * 80)

        severity_order = {Severity.LOW: 0, Severity.MEDIUM: 1, Severity.HIGH: 2, Severity.CRITICAL: 3}
        sorted_alerts = sorted(alerts, key=lambda a: severity_order.get(a.severity, 0), reverse=True)

        for alert in sorted_alerts:
            severity_text = self._get_severity_text(alert.severity)
            alert_type_text = self._get_alert_type_text(alert.alert_type)
            lines.append(
                f"{alert.nurse_id:<10s} {alert.dept_name:<10s} "
                f"{alert_type_text:<15s} {severity_text:<10s}"
            )

        return "\n".join(lines)

    def print_dept_comparison(self, dept_stats: Dict) -> str:
        """输出科室对比

        Args:
            dept_stats: 科室统计数据

        Returns:
            报告文本
        """
        if not dept_stats:
            return "没有科室统计数据"

        if not self.use_color or not self.console:
            return self._print_dept_comparison_text(dept_stats)

        table = Table(title="多科室横向对比")
        table.add_column("科室", style="cyan")
        table.add_column("假执行次数", justify="right", style="magenta")
        table.add_column("风险指数", justify="right", style="yellow")
        table.add_column("风险等级", style="bold")

        sorted_depts = sorted(dept_stats.items(), key=lambda x: x[1].get("risk_index", 0), reverse=True)

        for dept_name, stats in sorted_depts:
            severity = stats.get("max_severity", Severity.LOW)
            severity_color = self._get_severity_color(severity)
            severity_text = self._get_severity_text(severity)
            risk_index = stats.get("risk_index", 0)

            table.add_row(
                dept_name,
                str(stats.get("count", 0)),
                f"{risk_index:.2f}",
                f"[{severity_color}]{severity_text}[/{severity_color}]"
            )

        self.console.print(table)
        return ""

    def _print_dept_comparison_text(self, dept_stats: Dict) -> str:
        """生成纯文本科室对比"""
        lines = []
        lines.append("=" * 60)
        lines.append("多科室横向对比")
        lines.append("=" * 60)
        lines.append(f"{'科室':<12s} {'假执行次数':>10s} {'风险指数':>10s} {'风险等级':<10s}")
        lines.append("-" * 60)

        sorted_depts = sorted(dept_stats.items(), key=lambda x: x[1].get("risk_index", 0), reverse=True)

        for dept_name, stats in sorted_depts:
            severity_text = self._get_severity_text(stats.get("max_severity", Severity.LOW))
            risk_index = stats.get("risk_index", 0)
            count = stats.get("count", 0)
            lines.append(f"{dept_name:<12s} {count:>10d} {risk_index:>10.2f} {severity_text:<10s}")

        return "\n".join(lines)


def print_report(alerts: List[FakeExecutionAlert], format: str = "cli") -> None:
    """打印报告的便捷函数

    Args:
        alerts: 警报列表
        format: 输出格式（cli/text）
    """
    if format == "cli":
        report = FakeExecutionCLIReport(use_color=True)
        report.generate_summary_report(alerts)
        report.print_alert_table(alerts)
    else:
        report = FakeExecutionCLIReport(use_color=False)
        print(report._generate_summary_text(alerts))
        print(report._print_alert_table_text(alerts))


if __name__ == "__main__":
    # 简单测试
    from models import FakeExecutionAlert, AlertType, Severity
    from datetime import datetime

    test_alerts = [
        FakeExecutionAlert(
            nurse_id="N001",
            dept_name="心内科",
            alert_type=AlertType.IMPOSSIBLE_SPEED,
            severity=Severity.HIGH,
            evidence={"exec_per_minute": 30.0},
            details="执行间隔异常短：平均5秒"
        ),
        FakeExecutionAlert(
            nurse_id="N002",
            dept_name="急诊科",
            alert_type=AlertType.BATCH_SCAN,
            severity=Severity.CRITICAL,
            evidence={"exec_per_minute": 50.0},
            details="批量扫码：在10分钟内执行了65条医嘱"
        ),
        FakeExecutionAlert(
            nurse_id="N003",
            dept_name="ICU",
            alert_type=AlertType.SUSPICIOUS_PATTERN,
            severity=Severity.MEDIUM,
            evidence={"exec_per_minute": 25.0},
            details="可疑模式：执行间隔过于均匀"
        ),
    ]

    print("Testing CLI Report...")
    print("-" * 60)
    report = FakeExecutionCLIReport(use_color=False)
    report.generate_summary_report(test_alerts)
    print()
    report.print_alert_table(test_alerts)
    print("\nCLI Report test completed!")