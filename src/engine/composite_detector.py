"""假执行模式复合检测引擎 - 整合孤立森林和 EWMA，输出综合假执行风险评分"""
from typing import List, Dict, Tuple, Optional
from collections import defaultdict

from models import (
    NurseExecutionRecord,
    FakeExecutionAlert,
    AlertType,
    Severity,
    NurseFeatureVector
)
from engine.feature_extractor import extract_all_nurse_features
from engine.isolation_forest_detector import IsolationForestDetector, detect_batch_scan_anomalies
from engine.ewma_spc_engine import EWMAControlChart, detect_interval_series_anomalies


class CompositeFakeExecutionDetector:
    """复合假执行检测器

    结合孤立森林和 EWMA 控制图的复合检测引擎
    """

    def __init__(
        self,
        isolation_forest_contamination: float = 0.1,
        ewma_lambda: float = 0.3,
        impossible_speed_threshold: float = 30.0,
        batch_scan_threshold: int = 50
    ):
        """初始化复合检测器

        Args:
            isolation_forest_contamination: 孤立森林污染率
            ewma_lambda: EWMA 平滑系数
            impossible_speed_threshold: 不可能速度阈值（秒）
            batch_scan_threshold: 批量扫码阈值（10分钟内条数）
        """
        self.isolation_forest_contamination = isolation_forest_contamination
        self.ewma_lambda = ewma_lambda
        self.impossible_speed_threshold = impossible_speed_threshold
        self.batch_scan_threshold = batch_scan_threshold

        self._nurse_features: Dict[str, NurseFeatureVector] = {}
        self._is_trained = False

    def fit(self, execution_records: List[NurseExecutionRecord]) -> 'CompositeFakeExecutionDetector':
        """训练检测器

        Args:
            execution_records: 执行记录列表

        Returns:
            self
        """
        # 提取所有护士特征
        self._nurse_features = extract_all_nurse_features(execution_records)
        self._is_trained = True
        return self

    def detect(
        self,
        execution_records: List[NurseExecutionRecord]
    ) -> List[FakeExecutionAlert]:
        """检测假执行

        Args:
            execution_records: 执行记录列表

        Returns:
            FakeExecutionAlert 列表
        """
        if not execution_records:
            return []

        # 如果还没有训练，先训练
        if not self._is_trained:
            self.fit(execution_records)

        # 方法1：孤立森林批量扫码检测
        if self._nurse_features:
            isolation_forest_alerts = detect_batch_scan_anomalies(
                list(self._nurse_features.values()),
                contamination=self.isolation_forest_contamination
            )
        else:
            isolation_forest_alerts = []

        # 方法2：EWMA 执行间隔异常检测
        ewma_alerts = self._detect_ewma_anomalies(execution_records)

        # 方法3：规则基础的不可能速度检测
        rule_alerts = self._detect_rule_anomalies(execution_records)

        # 合并所有警报
        all_alerts = isolation_forest_alerts + ewma_alerts + rule_alerts

        # 去除重复（同一护士同一类型的警报保留最高严重程度）
        merged_alerts = self._merge_alerts(all_alerts)

        return merged_alerts

    def _detect_ewma_anomalies(
        self,
        execution_records: List[NurseExecutionRecord]
    ) -> List[FakeExecutionAlert]:
        """使用 EWMA 检测执行间隔异常

        Args:
            execution_records: 执行记录列表

        Returns:
            FakeExecutionAlert 列表
        """
        # 按护士分组
        nurse_records: Dict[str, List[NurseExecutionRecord]] = defaultdict(list)
        for record in execution_records:
            nurse_records[record.nurse_id].append(record)

        alerts = []

        for nurse_id, records in nurse_records.items():
            if len(records) < 5:
                continue

            # 按时间排序
            sorted_records = sorted(records, key=lambda r: r.scan_time)

            # 提取执行间隔序列
            intervals = [r.scan_exec_interval for r in sorted_records
                        if r.scan_exec_interval >= 0]

            if len(intervals) < 5:
                continue

            # 使用前半部分训练 EWMA
            train_size = len(intervals) // 2
            train_intervals = intervals[:train_size]
            test_intervals = intervals[train_size:]

            chart = EWMAControlChart(lambda_=self.ewma_lambda)
            chart.fit(train_intervals)

            # 检测测试集
            anomaly_indices = detect_interval_series_anomalies(
                test_intervals,
                lambda_=self.ewma_lambda
            )

            if anomaly_indices:
                dept_name = records[0].dept_name
                anomaly_count = len(anomaly_indices)

                # 计算严重程度
                severity = Severity.MEDIUM
                if anomaly_count > len(test_intervals) * 0.3:
                    severity = Severity.HIGH
                if anomaly_count > len(test_intervals) * 0.5:
                    severity = Severity.CRITICAL

                alert = FakeExecutionAlert(
                    nurse_id=nurse_id,
                    dept_name=dept_name,
                    alert_type=AlertType.IMPOSSIBLE_SPEED,
                    severity=severity,
                    evidence={
                        "anomaly_count": anomaly_count,
                        "total_test_count": len(test_intervals),
                        "anomaly_ratio": anomaly_count / len(test_intervals)
                    },
                    details=(
                        f"EWMA检测到执行间隔异常："
                        f"{anomaly_count}/{len(test_intervals)}条记录异常"
                    )
                )
                alerts.append(alert)

        return alerts

    def _detect_rule_anomalies(
        self,
        execution_records: List[NurseExecutionRecord]
    ) -> List[FakeExecutionAlert]:
        """基于规则的不可能速度检测

        Args:
            execution_records: 执行记录列表

        Returns:
            FakeExecutionAlert 列表
        """
        # 按护士分组
        nurse_records: Dict[str, List[NurseExecutionRecord]] = defaultdict(list)
        for record in execution_records:
            nurse_records[record.nurse_id].append(record)

        alerts = []

        for nurse_id, records in nurse_records.items():
            if not records:
                continue

            dept_name = records[0].dept_name

            # 检测执行间隔 < threshold 的记录
            impossible_records = [
                r for r in records
                if 0 <= r.scan_exec_interval < self.impossible_speed_threshold
            ]

            if len(impossible_records) >= 3:
                # 计算不可能速度占比
                impossible_ratio = len(impossible_records) / len(records)

                # 计算严重程度
                severity = Severity.LOW
                if impossible_ratio > 0.5:
                    severity = Severity.CRITICAL
                elif impossible_ratio > 0.3:
                    severity = Severity.HIGH
                elif impossible_ratio > 0.1:
                    severity = Severity.MEDIUM

                alert = FakeExecutionAlert(
                    nurse_id=nurse_id,
                    dept_name=dept_name,
                    alert_type=AlertType.IMPOSSIBLE_SPEED,
                    severity=severity,
                    evidence={
                        "impossible_count": len(impossible_records),
                        "total_count": len(records),
                        "impossible_ratio": impossible_ratio
                    },
                    details=(
                        f"规则检测：{len(impossible_records)}条记录执行间隔<{self.impossible_speed_threshold}秒"
                        f"（占比{impossible_ratio:.1%}）"
                    )
                )
                alerts.append(alert)

        return alerts

    def _merge_alerts(
        self,
        alerts: List[FakeExecutionAlert]
    ) -> List[FakeExecutionAlert]:
        """合并重复的警报

        Args:
            alerts: 原始警报列表

        Returns:
            合并后的警报列表
        """
        # 按 (nurse_id, alert_type) 分组，保留最高严重程度
        merged: Dict[Tuple[str, AlertType], FakeExecutionAlert] = {}

        severity_order = {
            Severity.LOW: 0,
            Severity.MEDIUM: 1,
            Severity.HIGH: 2,
            Severity.CRITICAL: 3
        }

        for alert in alerts:
            key = (alert.nurse_id, alert.alert_type)

            if key not in merged:
                merged[key] = alert
            else:
                # 保留更高严重程度
                existing = merged[key]
                if severity_order.get(alert.severity, 0) > severity_order.get(existing.severity, 0):
                    merged[key] = alert
                elif severity_order.get(alert.severity, 0) == severity_order.get(existing.severity, 0):
                    # 严重程度相同，合并证据
                    combined_evidence = dict(existing.evidence)
                    combined_evidence.update(alert.evidence)
                    merged[key] = FakeExecutionAlert(
                        nurse_id=alert.nurse_id,
                        dept_name=alert.dept_name,
                        alert_type=alert.alert_type,
                        severity=alert.severity,
                        evidence=combined_evidence,
                        details=f"{existing.details}; {alert.details}"
                    )

        return list(merged.values())

    def get_dept_stats(
        self,
        alerts: List[FakeExecutionAlert]
    ) -> Dict[str, Dict]:
        """获取科室统计数据

        Args:
            alerts: 警报列表

        Returns:
            Dict[dept_name, Dict] - 各科室统计
        """
        dept_data: Dict[str, Dict] = defaultdict(lambda: {
            "count": 0,
            "critical_count": 0,
            "high_count": 0,
            "nurses": set(),
            "max_severity": Severity.LOW
        })

        severity_order = {Severity.LOW: 0, Severity.MEDIUM: 1, Severity.HIGH: 2, Severity.CRITICAL: 3}

        for alert in alerts:
            stats = dept_data[alert.dept_name]
            stats["count"] += 1
            stats["nurses"].add(alert.nurse_id)

            if alert.severity == Severity.CRITICAL:
                stats["critical_count"] += 1
            if alert.severity == Severity.HIGH:
                stats["high_count"] += 1

            if severity_order.get(alert.severity, 0) > severity_order.get(stats["max_severity"], 0):
                stats["max_severity"] = alert.severity

        # 计算风险指数
        for dept_name, stats in dept_data.items():
            nurse_count = len(stats["nurses"])
            if nurse_count > 0:
                stats["risk_index"] = (
                    stats["count"] * 0.4 +
                    stats["critical_count"] * 3 +
                    stats["high_count"] * 2
                ) / nurse_count
            else:
                stats["risk_index"] = 0.0
            stats["nurse_count"] = nurse_count
            # 转换为列表以便序列化
            stats["nurses"] = list(stats["nurses"])

        return dict(dept_data)


def detect(
    execution_records: List[NurseExecutionRecord],
    **kwargs
) -> List[FakeExecutionAlert]:
    """便捷检测函数

    Args:
        execution_records: 执行记录列表
        **kwargs: 传递给 CompositeFakeExecutionDetector 的参数

    Returns:
        FakeExecutionAlert 列表
    """
    detector = CompositeFakeExecutionDetector(**kwargs)
    return detector.detect(execution_records)


if __name__ == "__main__":
    # 简单测试
    from datetime import datetime, timedelta

    print("Testing CompositeFakeExecutionDetector...")

    # 创建测试数据：正常记录 + 异常记录
    base_time = datetime(2026, 5, 1, 8, 0, 0)

    # 正常护士的记录
    normal_records = []
    for i in range(100):
        normal_records.append(NurseExecutionRecord(
            patient_id=f"P{i:03d}",
            nurse_id="N001",
            order_id=f"ORD{i:03d}",
            scan_time=base_time + timedelta(seconds=i * 60),
            exec_time=base_time + timedelta(seconds=i * 60 + 120),
            dept_name="心内科"
        ))

    # 异常护士的记录（执行间隔过短）
    fast_records = []
    for i in range(20):
        fast_records.append(NurseExecutionRecord(
            patient_id=f"P{i:03d}",
            nurse_id="N002",
            order_id=f"ORD{i:03d}",
            scan_time=base_time + timedelta(seconds=i * 5),
            exec_time=base_time + timedelta(seconds=i * 5 + 5),  # 5秒间隔
            dept_name="急诊科"
        ))

    # 混合
    all_records = normal_records + fast_records

    # 检测
    detector = CompositeFakeExecutionDetector()
    alerts = detector.detect(all_records)

    print(f"检测到 {len(alerts)} 个警报:")
    for alert in alerts:
        print(f"  - {alert.nurse_id} ({alert.dept_name}): {alert.alert_type.value} - {alert.severity.value}")
        print(f"    {alert.details}")

    # 科室统计
    dept_stats = detector.get_dept_stats(alerts)
    print(f"\n科室统计:")
    for dept, stats in dept_stats.items():
        print(f"  {dept}: {stats['count']}次, 风险指数={stats['risk_index']:.2f}")

    print("\nCompositeFakeExecutionDetector test completed!")