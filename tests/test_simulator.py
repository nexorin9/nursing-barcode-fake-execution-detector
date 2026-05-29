"""测试模拟数据生成器"""
import sys
from pathlib import Path
from datetime import datetime, timedelta

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from data.simulator import (
    generate_normal_records,
    generate_batch_scan_records,
    generate_impossible_speed_records,
    generate_suspicious_pattern_records,
    generate_simulated_data,
    NURSES,
    DEPARTMENTS,
)


def test_departments_and_nurses():
    """验证科室和护士定义"""
    assert len(DEPARTMENTS) > 0
    assert len(NURSES) > 0
    assert len(NURSES) == len(DEPARTMENTS)
    print("✓ 科室和护士定义正常")


def test_normal_records():
    """测试正常记录生成"""
    base_time = datetime(2026, 5, 1, 8, 0, 0)
    records = generate_normal_records(100, base_time)

    assert len(records) == 100
    for record in records:
        patient_id, nurse_id, order_id, scan_time, exec_time, dept_name = record
        assert patient_id.startswith(("P", "PT", "PAT"))
        assert nurse_id.startswith("N")
        assert order_id.startswith("ORD")
        assert scan_time < exec_time  # 执行时间必须晚于扫码时间
        assert (exec_time - scan_time).total_seconds() >= 30  # 正常间隔至少30秒
        assert dept_name in DEPARTMENTS

    print("✓ 正常记录生成正常")


def test_batch_scan_records():
    """测试批量扫码记录生成"""
    base_time = datetime(2026, 5, 1, 8, 0, 0)
    records = generate_batch_scan_records(5, base_time)  # 5个批次，每批50-80条

    # 应该有5个护士，每个护士50-80条记录
    assert len(records) >= 5 * 50
    assert len(records) <= 5 * 80

    # 检查时间间隔是否异常短
    for i, record in enumerate(records[:10]):
        patient_id, nurse_id, order_id, scan_time, exec_time, dept_name = record
        interval = (exec_time - scan_time).total_seconds()
        assert interval < 10  # 批量扫码间隔应该很短

    print("✓ 批量扫码记录生成正常")


def test_impossible_speed_records():
    """测试不可能速度记录生成"""
    base_time = datetime(2026, 5, 1, 8, 0, 0)
    records = generate_impossible_speed_records(50, base_time)

    assert len(records) == 50
    for record in records:
        patient_id, nurse_id, order_id, scan_time, exec_time, dept_name = record
        interval = (exec_time - scan_time).total_seconds()
        assert interval < 30  # 不可能速度应该小于30秒

    print("✓ 不可能速度记录生成正常")


def test_suspicious_pattern_records():
    """测试可疑模式记录生成"""
    base_time = datetime(2026, 5, 1, 8, 0, 0)
    records = generate_suspicious_pattern_records(5, base_time)

    # 应该有5个批次，每批30-50条
    assert len(records) >= 5 * 30
    assert len(records) <= 5 * 50

    print("✓ 可疑模式记录生成正常")


def test_simulated_data_generation():
    """测试完整模拟数据生成"""
    import tempfile
    import os

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        temp_path = f.name

    try:
        # 使用较小的值以便计算
        # batch_count = fake_count // 3 表示批次数
        # 每个 batch 生成 50-80 条记录
        # 所以 fake_count=3 会生成约 3*(50-80) = 150-240 条批量记录
        normal_count, fake_count = generate_simulated_data(
            normal_count=10,
            fake_count=3,  # 3 batches -> 150-240 batch records
            output_path=temp_path
        )

        assert normal_count == 10
        assert fake_count == 3

        # 验证文件存在且内容正确
        assert os.path.exists(temp_path)

        import csv
        with open(temp_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        # 应该有 header + 正常记录 + 批量记录（约150-240）+ 10 impossible + 10 suspicious
        # 总计约 170-260 条
        assert len(rows) > 100, f"Expected >100 rows, got {len(rows)}"

        # 验证列
        expected_columns = {'patient_id', 'nurse_id', 'order_id', 'scan_time', 'exec_time', 'dept_name'}
        assert set(rows[0].keys()) == expected_columns

        print(f"✓ 模拟数据生成正常（共 {len(rows)} 条记录）")

    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


if __name__ == "__main__":
    test_departments_and_nurses()
    test_normal_records()
    test_batch_scan_records()
    test_impossible_speed_records()
    test_suspicious_pattern_records()
    test_simulated_data_generation()
    print("\n所有测试通过！")