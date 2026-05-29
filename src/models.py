"""数据模型定义"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import List, Optional


class AlertType(Enum):
    """警报类型枚举"""
    IMPOSSIBLE_SPEED = "impossible_speed"  # 执行间隔异常短
    BATCH_SCAN = "batch_scan"  # 批量扫码
    SUSPICIOUS_PATTERN = "suspicious_pattern"  # 可疑模式


class Severity(Enum):
    """严重程度枚举"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class PatientRecord:
    """患者记录"""
    patient_id: str
    patient_name: str
    dept_name: str
    admission_date: datetime


@dataclass
class NurseExecutionRecord:
    """护士执行记录"""
    patient_id: str
    nurse_id: str
    order_id: str
    scan_time: datetime
    exec_time: datetime
    dept_name: str

    @property
    def scan_exec_interval(self) -> float:
        """扫码到执行的时间间隔（秒）"""
        return (self.exec_time - self.scan_time).total_seconds()


@dataclass
class BatchExecutionPattern:
    """批量执行模式"""
    nurse_id: str
    dept_name: str
    batch_start_time: datetime
    batch_end_time: datetime
    execution_count: int
    avg_interval: float


@dataclass
class FakeExecutionAlert:
    """假执行警报"""
    nurse_id: str
    dept_name: str
    alert_type: AlertType
    severity: Severity
    evidence: dict
    details: str

    def generate_description(self) -> str:
        """生成警报描述"""
        type_desc = {
            AlertType.IMPOSSIBLE_SPEED: "执行间隔异常短",
            AlertType.BATCH_SCAN: "批量扫码",
            AlertType.SUSPICIOUS_PATTERN: "可疑模式"
        }
        severity_desc = {
            Severity.LOW: "低风险",
            Severity.MEDIUM: "中风险",
            Severity.HIGH: "高风险",
            Severity.CRITICAL: "紧急"
        }
        return (
            f"护士 {self.nurse_id} 在 {self.dept_name} 科室发生 "
            f"{type_desc[self.alert_type]}，严重程度：{severity_desc[self.severity]}。"
            f"详情：{self.details}"
        )


@dataclass
class NurseFeatureVector:
    """护士特征向量"""
    nurse_id: str
    dept_name: str
    exec_per_minute: float
    avg_scan_exec_interval: float
    exec_interval_std: float
    batch_scan_frequency: float
    impossible_speed_ratio: float