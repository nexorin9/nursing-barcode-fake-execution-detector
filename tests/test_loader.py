"""测试数据加载器"""
import sys
import tempfile
import os
from pathlib import Path
from datetime import datetime

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from data.loader import (
    ExecutionRecord,
    NurseExecutionStats,
    load_execution_records_from_csv,
    load_execution_records_from_json,
    compute_nurse_stats,
    load_execution_records,
)


def test_execution_record():
    """测试 ExecutionRecord 数据类"""
    record = ExecutionRecord(
        patient_id="P12345",
        nurse_id="N001",
        order_id="ORD123456",
        scan_time=datetime(2026, 5, 1, 8, 0, 0),
        exec_time=datetime(2026, 5, 1, 8, 2, 0),
        dept_name="心内科"
    )

    assert record.patient_id == "P12345"
    assert record.nurse_id == "N001"
    assert record.scan_exec_interval == 120.0  # 2分钟 = 120秒

    print("✓ ExecutionRecord 数据类正常")


def test_load_from_csv():
    """测试从 CSV 加载数据"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write('patient_id,nurse_id,order_id,scan_time,exec_time,dept_name\n')
        f.write('P12345,N001,ORD123456,2026-05-01 08:00:00,2026-05-01 08:02:00,心内科\n')
        f.write('P67890,N001,ORD654321,2026-05-01 08:05:00,2026-05-01 08:07:00,心内科\n')
        f.write('P11111,N002,ORD111111,2026-05-01 09:00:00,2026-05-01 09:02:30,呼吸内科\n')
        temp_path = f.name

    try:
        records = load_execution_records_from_csv(temp_path)

        assert len(records) == 3
        assert records[0].nurse_id == "N001"
        assert records[0].scan_exec_interval == 120.0
        assert records[1].nurse_id == "N001"
        assert records[2].nurse_id == "N002"

        print("✓ CSV 加载正常")
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def test_load_from_json():
    """测试从 JSON 加载数据"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        import json
        data = [
            {
                "patient_id": "P12345",
                "nurse_id": "N001",
                "order_id": "ORD123456",
                "scan_time": "2026-05-01T08:00:00",
                "exec_time": "2026-05-01T08:02:00",
                "dept_name": "心内科"
            },
            {
                "patient_id": "P67890",
                "nurse_id": "N001",
                "order_id": "ORD654321",
                "scan_time": "2026-05-01T08:05:00",
                "exec_time": "2026-05-01T08:07:00",
                "dept_name": "心内科"
            }
        ]
        json.dump(data, f)
        temp_path = f.name

    try:
        records = load_execution_records_from_json(temp_path)

        assert len(records) == 2
        assert records[0].nurse_id == "N001"
        assert records[0].scan_exec_interval == 120.0

        print("✓ JSON 加载正常")
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def test_compute_nurse_stats():
    """测试护士统计计算"""
    records = [
        ExecutionRecord(
            patient_id="P12345",
            nurse_id="N001",
            order_id="ORD123456",
            scan_time=datetime(2026, 5, 1, 8, 0, 0),
            exec_time=datetime(2026, 5, 1, 8, 2, 0),
            dept_name="心内科"
        ),
        ExecutionRecord(
            patient_id="P67890",
            nurse_id="N001",
            order_id="ORD654321",
            scan_time=datetime(2026, 5, 1, 8, 5, 0),
            exec_time=datetime(2026, 5, 1, 8, 7, 0),
            dept_name="心内科"
        ),
        ExecutionRecord(
            patient_id="P11111",
            nurse_id="N002",
            order_id="ORD111111",
            scan_time=datetime(2026, 5, 1, 9, 0, 0),
            exec_time=datetime(2026, 5, 1, 9, 2, 30),
            dept_name="呼吸内科"
        )
    ]

    stats = compute_nurse_stats(records)

    assert "N001" in stats
    assert "N002" in stats
    assert stats["N001"].total_records == 2
    assert stats["N002"].total_records == 1
    assert stats["N001"].avg_exec_interval == 120.0  # 两个都是120秒

    print("✓ 护士统计计算正常")


def test_load_execution_records_auto():
    """测试自动选择加载方式"""
    # CSV
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write('patient_id,nurse_id,order_id,scan_time,exec_time,dept_name\n')
        f.write('P12345,N001,ORD123456,2026-05-01 08:00:00,2026-05-01 08:02:00,心内科\n')
        csv_path = f.name

    try:
        records = load_execution_records(csv_path)
        assert len(records) == 1
        print("✓ 自动选择加载方式（CSV）正常")
    finally:
        if os.path.exists(csv_path):
            os.unlink(csv_path)

    # JSON
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        import json
        json.dump([{
            "patient_id": "P12345",
            "nurse_id": "N001",
            "order_id": "ORD123456",
            "scan_time": "2026-05-01T08:00:00",
            "exec_time": "2026-05-01T08:02:00",
            "dept_name": "心内科"
        }], f)
        json_path = f.name

    try:
        records = load_execution_records(json_path)
        assert len(records) == 1
        print("✓ 自动选择加载方式（JSON）正常")
    finally:
        if os.path.exists(json_path):
            os.unlink(json_path)


if __name__ == "__main__":
    test_execution_record()
    test_load_from_csv()
    test_load_from_json()
    test_compute_nurse_stats()
    test_load_execution_records_auto()
    print("\n所有测试通过！")