"""时序特征提取引擎 - 将执行记录转换为可用于异常检测的特征向量"""
import math
import sys
from pathlib import Path
from typing import List, Dict, Tuple
from datetime import datetime

# Add parent directory to path for proper imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import NurseExecutionRecord, NurseFeatureVector


def calculate_std(intervals: List[float]) -> float:
    """计算标准差

    Args:
        intervals: 间隔列表

    Returns:
        标准差
    """
    if len(intervals) < 2:
        return 0.0
    mean = sum(intervals) / len(intervals)
    variance = sum((x - mean) ** 2 for x in intervals) / (len(intervals) - 1)
    return math.sqrt(variance)


def detect_batch_scan_events(
    records: List[NurseExecutionRecord],
    time_window_seconds: int = 600,
    batch_threshold: int = 50
) -> int:
    """检测批量扫码事件数量

    在给定时间窗口内执行记录数超过阈值视为一次批量扫码事件

    Args:
        records: 执行记录列表（已按时间排序）
        time_window_seconds: 时间窗口（秒）
        batch_threshold: 批量阈值

    Returns:
        批量扫码事件数量
    """
    if len(records) < batch_threshold:
        return 0

    # 按时间排序
    sorted_records = sorted(records, key=lambda r: r.scan_time)

    batch_count = 0
    i = 0
    while i < len(sorted_records):
        window_start = sorted_records[i].scan_time
        # 找出time_window_seconds内的所有记录
        window_end = datetime(
            window_start.year, window_start.month, window_start.day,
            window_start.hour, window_start.minute, window_start.second
        )
        from datetime import timedelta
        window_end = window_start + timedelta(seconds=time_window_seconds)

        count = 0
        j = i
        while j < len(sorted_records) and sorted_records[j].scan_time <= window_end:
            count += 1
            j += 1

        if count >= batch_threshold:
            batch_count += 1
            i = j  # 跳过已处理的记录
        else:
            i += 1

    return batch_count


def extract_nurse_features(
    nurse_id: str,
    dept_name: str,
    records: List[NurseExecutionRecord]
) -> NurseFeatureVector:
    """提取护士特征向量

    Args:
        nurse_id: 护士ID
        dept_name: 科室名称
        records: 该护士的执行记录列表

    Returns:
        NurseFeatureVector 特征向量
    """
    if not records:
        return NurseFeatureVector(
            nurse_id=nurse_id,
            dept_name=dept_name,
            exec_per_minute=0.0,
            avg_scan_exec_interval=0.0,
            exec_interval_std=0.0,
            batch_scan_frequency=0.0,
            impossible_speed_ratio=0.0
        )

    # 按时间排序
    sorted_records = sorted(records, key=lambda r: r.scan_time)

    # 计算执行间隔
    intervals = [r.scan_exec_interval for r in sorted_records if r.scan_exec_interval >= 0]

    # 特征1：单位时间内执行记录数量（exec_per_minute）
    if len(sorted_records) >= 2:
        time_span = (sorted_records[-1].scan_time - sorted_records[0].scan_time).total_seconds() / 60.0
        if time_span > 0:
            exec_per_minute = len(sorted_records) / time_span
        else:
            exec_per_minute = len(sorted_records)
    else:
        exec_per_minute = 0.0

    # 特征2：平均扫码→执行间隔（avg_scan_exec_interval）
    avg_scan_exec_interval = sum(intervals) / len(intervals) if intervals else 0.0

    # 特征3：执行间隔标准差（exec_interval_std）
    exec_interval_std = calculate_std(intervals)

    # 特征4：批量扫码事件频率（batch_scan_frequency）
    batch_count = detect_batch_scan_events(sorted_records)
    if len(sorted_records) >= 2:
        time_span_hours = (sorted_records[-1].scan_time - sorted_records[0].scan_time).total_seconds() / 3600.0
        if time_span_hours > 0:
            batch_scan_frequency = batch_count / time_span_hours
        else:
            batch_scan_frequency = float(batch_count)
    else:
        batch_scan_frequency = 0.0

    # 特征5：执行间隔<30s 的记录占比（impossible_speed_ratio）
    impossible_count = sum(1 for interval in intervals if interval < 30)
    impossible_speed_ratio = impossible_count / len(intervals) if intervals else 0.0

    return NurseFeatureVector(
        nurse_id=nurse_id,
        dept_name=dept_name,
        exec_per_minute=exec_per_minute,
        avg_scan_exec_interval=avg_scan_exec_interval,
        exec_interval_std=exec_interval_std,
        batch_scan_frequency=batch_scan_frequency,
        impossible_speed_ratio=impossible_speed_ratio
    )


def extract_all_nurse_features(
    records: List[NurseExecutionRecord]
) -> Dict[str, NurseFeatureVector]:
    """提取所有护士的特征向量

    Args:
        records: 所有执行记录

    Returns:
        Dict[nurse_id, NurseFeatureVector]
    """
    # 按护士分组
    nurse_records: Dict[str, List[NurseExecutionRecord]] = {}
    nurse_depts: Dict[str, str] = {}

    for record in records:
        if record.nurse_id not in nurse_records:
            nurse_records[record.nurse_id] = []
            nurse_depts[record.nurse_id] = record.dept_name
        nurse_records[record.nurse_id].append(record)

    # 提取每个护士的特征
    features: Dict[str, NurseFeatureVector] = {}
    for nurse_id, recs in nurse_records.items():
        features[nurse_id] = extract_nurse_features(
            nurse_id,
            nurse_depts[nurse_id],
            recs
        )

    return features


def features_to_array(features: List[NurseFeatureVector]) -> List[List[float]]:
    """将特征向量列表转换为二维数组（用于机器学习模型）

    Args:
        features: 特征向量列表

    Returns:
        二维数组，每行是一个特征向量
    """
    result = []
    for f in features:
        result.append([
            f.exec_per_minute,
            f.avg_scan_exec_interval,
            f.exec_interval_std,
            f.batch_scan_frequency,
            f.impossible_speed_ratio
        ])
    return result


if __name__ == "__main__":
    # 简单测试
    from datetime import datetime, timedelta

    test_records = [
        NurseExecutionRecord(
            patient_id="P001",
            nurse_id="N001",
            order_id="ORD001",
            scan_time=datetime(2026, 5, 1, 8, 0, 0),
            exec_time=datetime(2026, 5, 1, 8, 2, 0),
            dept_name="心内科"
        ),
        NurseExecutionRecord(
            patient_id="P002",
            nurse_id="N001",
            order_id="ORD002",
            scan_time=datetime(2026, 5, 1, 8, 0, 5),
            exec_time=datetime(2026, 5, 1, 8, 2, 5),
            dept_name="心内科"
        ),
    ]

    feature = extract_nurse_features("N001", "心内科", test_records)
    print(f"护士: {feature.nurse_id}")
    print(f"科室: {feature.dept_name}")
    print(f"每分钟执行数: {feature.exec_per_minute:.4f}")
    print(f"平均间隔: {feature.avg_scan_exec_interval:.2f}s")
    print(f"间隔标准差: {feature.exec_interval_std:.2f}")
    print(f"批量扫码频率: {feature.batch_scan_frequency:.4f}")
    print(f"不可能速度占比: {feature.impossible_speed_ratio:.4f}")