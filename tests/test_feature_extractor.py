"""测试时序特征提取引擎"""
import sys
from pathlib import Path
from datetime import datetime, timedelta

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from engine.feature_extractor import (
    calculate_std,
    detect_batch_scan_events,
    extract_nurse_features,
    extract_all_nurse_features,
    features_to_array,
)
from models import NurseExecutionRecord, NurseFeatureVector


def test_calculate_std():
    """测试标准差计算"""
    # 正常情况
    intervals = [100.0, 120.0, 140.0, 110.0, 130.0]
    std = calculate_std(intervals)
    assert std > 0, "Standard deviation should be positive"
    print(f"✓ 标准差计算正常 (std={std:.2f})")

    # 单一值
    std_single = calculate_std([100.0])
    assert std_single == 0.0, "Single value should have std=0"
    print("✓ 单一值标准差为0")

    # 空列表
    std_empty = calculate_std([])
    assert std_empty == 0.0, "Empty list should have std=0"
    print("✓ 空列表标准差为0")


def test_detect_batch_scan_events():
    """测试批量扫码事件检测"""
    # 场景1：记录数少于阈值
    records = [
        NurseExecutionRecord(
            patient_id=f"P{i:03d}", nurse_id="N001", order_id=f"ORD{i:03d}",
            scan_time=datetime(2026, 5, 1, 8, 0, i),
            exec_time=datetime(2026, 5, 1, 8, 0, i + 2),
            dept_name="心内科"
        )
        for i in range(10)
    ]
    batch_count = detect_batch_scan_events(records)
    assert batch_count == 0, "Should not detect batch scan when below threshold"
    print("✓ 记录数少于阈值时不检测为批量扫码")

    # 场景2：60条记录，10分钟内，符合批量扫码条件
    batch_records = []
    base = datetime(2026, 5, 1, 8, 0, 0)
    for i in range(60):
        batch_records.append(NurseExecutionRecord(
            patient_id=f"P{i:03d}", nurse_id="N002", order_id=f"ORD{i:03d}",
            scan_time=base + timedelta(seconds=i),
            exec_time=base + timedelta(seconds=i + 1),
            dept_name="急诊科"
        ))
    batch_count = detect_batch_scan_events(batch_records)
    assert batch_count >= 1, "Should detect at least one batch scan event"
    print(f"✓ 批量扫码事件检测正常 (检测到 {batch_count} 次)")


def test_extract_nurse_features():
    """测试护士特征提取"""
    # 正常执行记录
    normal_records = [
        NurseExecutionRecord(
            patient_id="P001", nurse_id="N001", order_id="ORD001",
            scan_time=datetime(2026, 5, 1, 8, 0, 0),
            exec_time=datetime(2026, 5, 1, 8, 2, 0),
            dept_name="心内科"
        ),
        NurseExecutionRecord(
            patient_id="P002", nurse_id="N001", order_id="ORD002",
            scan_time=datetime(2026, 5, 1, 8, 0, 30),
            exec_time=datetime(2026, 5, 1, 8, 2, 30),
            dept_name="心内科"
        ),
    ]

    feature = extract_nurse_features("N001", "心内科", normal_records)

    assert feature.nurse_id == "N001"
    assert feature.dept_name == "心内科"
    assert feature.exec_per_minute > 0
    assert feature.avg_scan_exec_interval == 120.0  # 2分钟
    assert feature.exec_interval_std == 0.0  # 相同间隔，标准差为0
    assert feature.batch_scan_frequency == 0.0
    assert feature.impossible_speed_ratio == 0.0  # 正常间隔>30s
    print("✓ 正常执行记录特征提取正常")

    # 空记录
    empty_feature = extract_nurse_features("N999", "未知科室", [])
    assert empty_feature.exec_per_minute == 0.0
    assert empty_feature.avg_scan_exec_interval == 0.0
    assert empty_feature.exec_interval_std == 0.0
    assert empty_feature.batch_scan_frequency == 0.0
    assert empty_feature.impossible_speed_ratio == 0.0
    print("✓ 空记录特征提取正常")


def test_extract_nurse_features_with_impossible_speed():
    """测试不可能速度检测"""
    # 不可能速度记录（间隔<30s）
    fast_records = []
    base = datetime(2026, 5, 1, 8, 0, 0)
    for i in range(10):
        fast_records.append(NurseExecutionRecord(
            patient_id=f"P{i:03d}", nurse_id="N003", order_id=f"ORD{i:03d}",
            scan_time=base + timedelta(seconds=i),
            exec_time=base + timedelta(seconds=i + 5),  # 5秒间隔
            dept_name="ICU"
        ))

    feature = extract_nurse_features("N003", "ICU", fast_records)
    assert feature.impossible_speed_ratio == 1.0, "All records are impossible speed"
    print(f"✓ 不可能速度检测正常 (impossible_speed_ratio={feature.impossible_speed_ratio:.4f})")


def test_extract_all_nurse_features():
    """测试批量提取所有护士特征"""
    records = [
        NurseExecutionRecord(
            patient_id="P001", nurse_id="N001", order_id="ORD001",
            scan_time=datetime(2026, 5, 1, 8, 0, 0),
            exec_time=datetime(2026, 5, 1, 8, 2, 0),
            dept_name="心内科"
        ),
        NurseExecutionRecord(
            patient_id="P002", nurse_id="N002", order_id="ORD002",
            scan_time=datetime(2026, 5, 1, 8, 0, 0),
            exec_time=datetime(2026, 5, 1, 8, 2, 0),
            dept_name="呼吸内科"
        ),
    ]

    features = extract_all_nurse_features(records)

    assert len(features) == 2
    assert "N001" in features
    assert "N002" in features
    print(f"✓ 批量特征提取正常 (共 {len(features)} 个护士)")


def test_features_to_array():
    """测试特征向量转换为数组"""
    features = [
        NurseFeatureVector(
            nurse_id="N001",
            dept_name="心内科",
            exec_per_minute=2.0,
            avg_scan_exec_interval=120.0,
            exec_interval_std=10.0,
            batch_scan_frequency=0.5,
            impossible_speed_ratio=0.1
        ),
        NurseFeatureVector(
            nurse_id="N002",
            dept_name="急诊科",
            exec_per_minute=3.0,
            avg_scan_exec_interval=90.0,
            exec_interval_std=15.0,
            batch_scan_frequency=0.8,
            impossible_speed_ratio=0.2
        ),
    ]

    arr = features_to_array(features)

    assert len(arr) == 2
    assert len(arr[0]) == 5  # 5个特征
    assert arr[0] == [2.0, 120.0, 10.0, 0.5, 0.1]
    assert arr[1] == [3.0, 90.0, 15.0, 0.8, 0.2]
    print("✓ 特征向量转换为数组正常")


if __name__ == "__main__":
    test_calculate_std()
    test_detect_batch_scan_events()
    test_extract_nurse_features()
    test_extract_nurse_features_with_impossible_speed()
    test_extract_all_nurse_features()
    test_features_to_array()
    print("\n所有特征提取测试通过！")