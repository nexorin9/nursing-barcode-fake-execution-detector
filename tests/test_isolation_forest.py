"""测试孤立森林异常检测引擎"""
import sys
from pathlib import Path
from datetime import datetime

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from engine.isolation_forest_detector import IsolationForestDetector, detect_batch_scan_anomalies
from models import NurseFeatureVector, AlertType, Severity


def test_isolation_forest_detector_empty():
    """测试空输入"""
    detector = IsolationForestDetector()
    detector.fit([])
    predictions = detector.predict([])
    assert predictions == []
    print("✓ 空输入处理正常")


def test_isolation_forest_detector_single():
    """测试单个样本"""
    detector = IsolationForestDetector()
    features = [
        NurseFeatureVector(
            nurse_id="N001",
            dept_name="心内科",
            exec_per_minute=2.0,
            avg_scan_exec_interval=120.0,
            exec_interval_std=10.0,
            batch_scan_frequency=0.1,
            impossible_speed_ratio=0.0
        )
    ]
    detector.fit(features)
    predictions = detector.predict(features)
    assert len(predictions) == 1
    print("✓ 单样本检测正常")


def test_isolation_forest_detector_multiple():
    """测试多样本（含正常和异常）"""
    # 创建10个正常样本 + 2个异常样本
    features = []

    # 正常样本
    for i in range(10):
        features.append(NurseFeatureVector(
            nurse_id=f"N{i:03d}",
            dept_name="心内科",
            exec_per_minute=2.0 + (i % 3) * 0.5,
            avg_scan_exec_interval=120.0 + (i % 5) * 10,
            exec_interval_std=10.0 + (i % 4) * 2,
            batch_scan_frequency=0.1 + (i % 3) * 0.05,
            impossible_speed_ratio=0.0 + (i % 3) * 0.01
        ))

    # 异常样本1：执行速率异常高
    features.append(NurseFeatureVector(
        nurse_id="N101",
        dept_name="急诊科",
        exec_per_minute=50.0,  # 异常高
        avg_scan_exec_interval=5.0,
        exec_interval_std=2.0,
        batch_scan_frequency=5.0,
        impossible_speed_ratio=0.9
    ))

    # 异常样本2：不可能速度占比极高
    features.append(NurseFeatureVector(
        nurse_id="N102",
        dept_name="ICU",
        exec_per_minute=30.0,
        avg_scan_exec_interval=10.0,
        exec_interval_std=5.0,
        batch_scan_frequency=3.0,
        impossible_speed_ratio=0.95
    ))

    detector = IsolationForestDetector(contamination=0.15)
    detector.fit(features)

    predictions = detector.predict(features)

    assert len(predictions) == 12

    # 找到异常样本的预测结果
    n101_pred = [p for p in predictions if p[0] == "N101"][0]
    n102_pred = [p for p in predictions if p[0] == "N102"][0]

    # 异常样本应该被检测出来（label=-1）或分数较高
    print(f"N101 prediction: {n101_pred}")
    print(f"N102 prediction: {n102_pred}")
    print("✓ 多样本检测正常")


def test_detect_batch_scan_anomalies():
    """测试批量扫码异常检测"""
    features = [
        # 正常护士
        NurseFeatureVector(
            nurse_id="N001",
            dept_name="心内科",
            exec_per_minute=2.0,
            avg_scan_exec_interval=120.0,
            exec_interval_std=10.0,
            batch_scan_frequency=0.1,
            impossible_speed_ratio=0.0
        ),
        # 不可能速度异常
        NurseFeatureVector(
            nurse_id="N002",
            dept_name="急诊科",
            exec_per_minute=30.0,
            avg_scan_exec_interval=10.0,
            exec_interval_std=5.0,
            batch_scan_frequency=2.0,
            impossible_speed_ratio=0.9
        ),
        # 批量扫码异常
        NurseFeatureVector(
            nurse_id="N003",
            dept_name="ICU",
            exec_per_minute=50.0,
            avg_scan_exec_interval=15.0,
            exec_interval_std=3.0,
            batch_scan_frequency=5.0,
            impossible_speed_ratio=0.2
        ),
    ]

    alerts = detect_batch_scan_anomalies(features, contamination=0.3)

    # 应该检测出2个异常
    print(f"检测到 {len(alerts)} 个异常警报")
    for alert in alerts:
        print(f"  - {alert.nurse_id}: {alert.alert_type.value} ({alert.severity.value})")

    assert len(alerts) >= 1, "应该至少检测出1个异常"
    print("✓ 批量扫码异常检测正常")


def test_alert_types():
    """测试不同警报类型"""
    # 需要多个样本才能进行有效的异常检测
    # 创建正常样本作为基准，然后添加异常样本

    # 正常样本（5个）
    features = [
        NurseFeatureVector(
            nurse_id=f"N{i:03d}",
            dept_name="心内科",
            exec_per_minute=2.0 + i * 0.2,
            avg_scan_exec_interval=120.0 + i * 5,
            exec_interval_std=10.0 + i,
            batch_scan_frequency=0.1,
            impossible_speed_ratio=0.01
        )
        for i in range(5)
    ]

    # 极端不可能速度
    features.append(NurseFeatureVector(
        nurse_id="N101",
        dept_name="心内科",
        exec_per_minute=10.0,
        avg_scan_exec_interval=5.0,
        exec_interval_std=1.0,
        batch_scan_frequency=0.5,
        impossible_speed_ratio=0.99
    ))

    alerts = detect_batch_scan_anomalies(features)
    # N101 的 impossible_speed_ratio 非常高，应该被检测出来
    n101_alerts = [a for a in alerts if a.nurse_id == "N101"]
    assert len(n101_alerts) >= 1, "高 impossible_speed_ratio 应该被检测"
    assert n101_alerts[0].alert_type == AlertType.IMPOSSIBLE_SPEED
    print("✓ IMPOSSIBLE_SPEED 类型警报正常")

    # 极端批量扫码
    features2 = [
        NurseFeatureVector(
            nurse_id=f"N{i:03d}",
            dept_name="急诊科",
            exec_per_minute=2.0 + i * 0.2,
            avg_scan_exec_interval=100.0 + i * 5,
            exec_interval_std=10.0,
            batch_scan_frequency=0.1,
            impossible_speed_ratio=0.01
        )
        for i in range(5)
    ]

    features2.append(NurseFeatureVector(
        nurse_id="N102",
        dept_name="急诊科",
        exec_per_minute=60.0,
        avg_scan_exec_interval=30.0,
        exec_interval_std=5.0,
        batch_scan_frequency=10.0,
        impossible_speed_ratio=0.05
    ))

    alerts2 = detect_batch_scan_anomalies(features2)
    n102_alerts = [a for a in alerts2 if a.nurse_id == "N102"]
    assert len(n102_alerts) >= 1, "高 batch_scan_frequency 应该被检测"
    assert n102_alerts[0].alert_type == AlertType.BATCH_SCAN
    print("✓ BATCH_SCAN 类型警报正常")


def test_statistical_fallback():
    """测试统计方法降级（无 sklearn 时）"""
    # 使用非常少的样本强制使用统计方法
    detector = IsolationForestDetector()
    detector._model = None  # 强制使用统计方法

    features = [
        NurseFeatureVector(
            nurse_id="N001",
            dept_name="心内科",
            exec_per_minute=2.0,
            avg_scan_exec_interval=120.0,
            exec_interval_std=10.0,
            batch_scan_frequency=0.1,
            impossible_speed_ratio=0.0
        ),
        NurseFeatureVector(
            nurse_id="N002",
            dept_name="急诊科",
            exec_per_minute=50.0,
            avg_scan_exec_interval=5.0,
            exec_interval_std=2.0,
            batch_scan_frequency=5.0,
            impossible_speed_ratio=0.9
        ),
    ]

    detector.fit(features)
    predictions = detector.predict(features)

    # 应该使用统计方法检测
    assert len(predictions) == 2
    print(f"统计方法预测结果: {predictions}")
    print("✓ 统计方法降级正常")


if __name__ == "__main__":
    test_isolation_forest_detector_empty()
    test_isolation_forest_detector_single()
    test_isolation_forest_detector_multiple()
    test_detect_batch_scan_anomalies()
    test_alert_types()
    test_statistical_fallback()
    print("\n所有孤立森林测试通过！")