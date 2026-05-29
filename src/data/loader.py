"""数据加载器 - 读取 CSV/JSON 格式的执行记录"""
import csv
import json
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

# Add parent directory to path for proper imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import NurseExecutionRecord


@dataclass
class ExecutionRecord:
    """执行记录数据类"""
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

    def to_nurse_execution_record(self) -> NurseExecutionRecord:
        """转换为 NurseExecutionRecord"""
        return NurseExecutionRecord(
            patient_id=self.patient_id,
            nurse_id=self.nurse_id,
            order_id=self.order_id,
            scan_time=self.scan_time,
            exec_time=self.exec_time,
            dept_name=self.dept_name
        )


@dataclass
class NurseExecutionStats:
    """护士执行统计"""
    nurse_id: str
    dept_name: str
    total_records: int = 0
    batch_scan_count: int = 0
    avg_exec_interval: float = 0.0
    min_exec_interval: float = float('inf')
    max_exec_interval: float = 0.0
    records: List[ExecutionRecord] = field(default_factory=list)

    def compute_stats(self):
        """计算统计数据"""
        if not self.records:
            return

        self.total_records = len(self.records)
        intervals = [r.scan_exec_interval for r in self.records]

        # 批量扫码：同一护士在10分钟内执行>50条医嘱
        # 检测方法：按时间排序，相邻记录间隔<10秒的视为批量扫码事件
        batch_threshold = 50  # 10分钟内超过50条
        time_window = 600  # 10分钟=600秒

        self.records.sort(key=lambda r: r.scan_time)

        # 简单批量检测：统计连续短间隔记录
        batch_count = 0
        for i in range(1, len(self.records)):
            interval = (self.records[i].scan_time - self.records[i-1].scan_time).total_seconds()
            if interval < 10:  # 间隔小于10秒认为是批量扫码
                batch_count += 1

        # 如果批量扫码记录超过阈值，认为存在批量扫码
        if batch_count > 10:
            self.batch_scan_count = batch_count

        self.avg_exec_interval = sum(intervals) / len(intervals)
        self.min_exec_interval = min(intervals)
        self.max_exec_interval = max(intervals)


def load_execution_records_from_csv(csv_path: str) -> List[ExecutionRecord]:
    """从 CSV 文件加载执行记录

    Args:
        csv_path: CSV 文件路径

    Returns:
        ExecutionRecord 列表
    """
    records = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            record = ExecutionRecord(
                patient_id=row['patient_id'],
                nurse_id=row['nurse_id'],
                order_id=row['order_id'],
                scan_time=datetime.strptime(row['scan_time'], '%Y-%m-%d %H:%M:%S'),
                exec_time=datetime.strptime(row['exec_time'], '%Y-%m-%d %H:%M:%S'),
                dept_name=row['dept_name']
            )
            records.append(record)
    return records


def load_execution_records_from_json(json_path: str) -> List[ExecutionRecord]:
    """从 JSON 文件加载执行记录

    Args:
        json_path: JSON 文件路径

    Returns:
        ExecutionRecord 列表
    """
    records = []
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if isinstance(data, list):
        items = data
    elif isinstance(data, dict) and 'records' in data:
        items = data['records']
    else:
        items = [data]

    for item in items:
        record = ExecutionRecord(
            patient_id=item['patient_id'],
            nurse_id=item['nurse_id'],
            order_id=item['order_id'],
            scan_time=datetime.fromisoformat(item['scan_time']),
            exec_time=datetime.fromisoformat(item['exec_time']),
            dept_name=item['dept_name']
        )
        records.append(record)
    return records


def compute_nurse_stats(records: List[ExecutionRecord]) -> Dict[str, NurseExecutionStats]:
    """计算每个护士的执行统计

    Args:
        records: 执行记录列表

    Returns:
        Dict[nurse_id, NurseExecutionStats]
    """
    nurse_records: Dict[str, List[ExecutionRecord]] = {}

    for record in records:
        if record.nurse_id not in nurse_records:
            nurse_records[record.nurse_id] = []
        nurse_records[record.nurse_id].append(record)

    stats = {}
    for nurse_id, recs in nurse_records.items():
        dept_name = recs[0].dept_name if recs else ""
        stat = NurseExecutionStats(
            nurse_id=nurse_id,
            dept_name=dept_name,
            records=recs
        )
        stat.compute_stats()
        stats[nurse_id] = stat

    return stats


def load_execution_records(path: str) -> List[ExecutionRecord]:
    """根据文件扩展名自动选择加载方式

    Args:
        path: 文件路径

    Returns:
        ExecutionRecord 列表
    """
    p = Path(path)
    suffix = p.suffix.lower()

    if suffix == '.csv':
        return load_execution_records_from_csv(path)
    elif suffix == '.json':
        return load_execution_records_from_json(path)
    else:
        raise ValueError(f"Unsupported file format: {suffix}")