"""模拟数据生成器 - 生成包含正常执行和假执行模式的 CSV 数据"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Tuple

# 科室列表
DEPARTMENTS = [
    "心内科", "呼吸内科", "消化内科", "神经内科", "肾内科",
    "普外科", "骨科", "神经外科", "泌尿外科", "心外科",
    "儿科", "妇产科", "急诊科", "ICU", "肿瘤科"
]

# 护士列表（每个科室2-3名护士）
NURSES = {
    dept: [f"N{dentifier}{i:02d}" for i in range(1, random.randint(3, 5))]
    for dentifier, dept in enumerate(DEPARTMENTS, start=1)
}

# 患者前缀
PATIENT_PREFIXES = ["P", "PT", "PAT"]


def generate_normal_records(count: int, base_time: datetime) -> List[Tuple[str, str, str, datetime, datetime, str]]:
    """生成正常执行记录

    Args:
        count: 生成记录数
        base_time: 基准时间

    Returns:
        List of (patient_id, nurse_id, order_id, scan_time, exec_time, dept_name)
    """
    records = []
    for i in range(count):
        dept = random.choice(DEPARTMENTS)
        nurse_id = random.choice(NURSES[dept])
        patient_id = f"{random.choice(PATIENT_PREFIXES)}{random.randint(10000, 99999)}"
        order_id = f"ORD{random.randint(100000, 999999)}"

        # 扫码时间：从基准时间开始，随机偏移
        scan_time = base_time + timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59)
        )

        # 执行间隔服从正态分布（mean=120s, std=30s）
        interval_seconds = max(30, random.gauss(120, 30))
        exec_time = scan_time + timedelta(seconds=interval_seconds)

        records.append((patient_id, nurse_id, order_id, scan_time, exec_time, dept))

    return records


def generate_batch_scan_records(count: int, base_time: datetime) -> List[Tuple[str, str, str, datetime, datetime, str]]:
    """生成假执行模式1：批量扫码记录

    同一护士在10分钟内执行>50条医嘱，时间间隔异常短

    Args:
        count: 生成记录数
        base_time: 基准时间

    Returns:
        List of (patient_id, nurse_id, order_id, scan_time, exec_time, dept_name)
    """
    records = []
    for _ in range(count):
        dept = random.choice(DEPARTMENTS)
        nurse_id = random.choice(NURSES[dept])

        # 选择一个基准时间，批量扫码发生在10分钟内
        batch_start = base_time + timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )

        # 生成 50-80 条批量扫码记录，时间间隔异常短（0.1-2秒）
        batch_count = random.randint(50, 80)
        for j in range(batch_count):
            patient_id = f"{random.choice(PATIENT_PREFIXES)}{random.randint(10000, 99999)}"
            order_id = f"ORD{random.randint(100000, 999999)}"

            # 时间间隔异常短
            scan_time = batch_start + timedelta(seconds=j * random.uniform(0.1, 2.0))
            # 批量扫码时，执行时间几乎等于扫码时间
            exec_time = scan_time + timedelta(seconds=random.uniform(0.1, 1.0))

            records.append((patient_id, nurse_id, order_id, scan_time, exec_time, dept))

    return records


def generate_impossible_speed_records(count: int, base_time: datetime) -> List[Tuple[str, str, str, datetime, datetime, str]]:
    """生成假执行模式2：扫码→执行间隔<30s 记录

    物理上不可能的速度

    Args:
        count: 生成记录数
        base_time: 基准时间

    Returns:
        List of (patient_id, nurse_id, order_id, scan_time, exec_time, dept_name)
    """
    records = []
    for i in range(count):
        dept = random.choice(DEPARTMENTS)
        nurse_id = random.choice(NURSES[dept])
        patient_id = f"{random.choice(PATIENT_PREFIXES)}{random.randint(10000, 99999)}"
        order_id = f"ORD{random.randint(100000, 999999)}"

        scan_time = base_time + timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59)
        )

        # 执行间隔 < 30s（几乎同时）
        interval_seconds = random.uniform(0.1, 29.0)
        exec_time = scan_time + timedelta(seconds=interval_seconds)

        records.append((patient_id, nurse_id, order_id, scan_time, exec_time, dept))

    return records


def generate_suspicious_pattern_records(count: int, base_time: datetime) -> List[Tuple[str, str, str, datetime, datetime, str]]:
    """生成假执行模式3：批量扫码后无实际执行时间戳匹配

    批量扫码记录，但执行时间戳间隔异常均匀（像是固定间隔生成的）

    Args:
        count: 生成记录数
        base_time: 基准时间

    Returns:
        List of (patient_id, nurse_id, order_id, scan_time, exec_time, dept_name)
    """
    records = []
    for _ in range(count):
        dept = random.choice(DEPARTMENTS)
        nurse_id = random.choice(NURSES[dept])

        batch_start = base_time + timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )

        # 生成固定间隔的批量扫码（每5秒一条，持续一段时间）
        batch_count = random.randint(30, 50)
        fixed_interval = 5.0  # 固定5秒间隔
        for j in range(batch_count):
            patient_id = f"{random.choice(PATIENT_PREFIXES)}{random.randint(10000, 99999)}"
            order_id = f"ORD{random.randint(100000, 999999)}"

            scan_time = batch_start + timedelta(seconds=j * fixed_interval)
            # 执行时间几乎相同（可疑的固定模式）
            exec_time = scan_time + timedelta(seconds=random.uniform(0.1, 2.0))

            records.append((patient_id, nurse_id, order_id, scan_time, exec_time, dept))

    return records


def generate_simulated_data(
    normal_count: int = 1000,
    fake_count: int = 200,
    output_path: str = "data/execution_records.csv"
) -> Tuple[int, int]:
    """生成模拟数据

    Args:
        normal_count: 正常记录数
        fake_count: 假执行记录数（会分配到三种模式）
        output_path: 输出路径

    Returns:
        (正常记录数, 假执行记录数)
    """
    base_time = datetime(2026, 5, 1, 8, 0, 0)

    # 生成各类记录
    normal_records = generate_normal_records(normal_count, base_time)

    # 分配假执行记录到三种模式
    batch_count = fake_count // 3
    impossible_count = fake_count // 3
    suspicious_count = fake_count - batch_count - impossible_count

    batch_records = generate_batch_scan_records(batch_count, base_time)
    impossible_records = generate_impossible_speed_records(impossible_count, base_time)
    suspicious_records = generate_suspicious_pattern_records(suspicious_count, base_time)

    # 合并所有记录
    all_records = normal_records + batch_records + impossible_records + suspicious_records

    # 打乱顺序
    random.shuffle(all_records)

    # 确保输出目录存在
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # 写入 CSV
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['patient_id', 'nurse_id', 'order_id', 'scan_time', 'exec_time', 'dept_name'])
        for record in all_records:
            writer.writerow([
                record[0],
                record[1],
                record[2],
                record[3].strftime('%Y-%m-%d %H:%M:%S'),
                record[4].strftime('%Y-%m-%d %H:%M:%S'),
                record[5]
            ])

    return normal_count, fake_count


if __name__ == "__main__":
    normal, fake = generate_simulated_data()
    print(f"生成完成：{normal} 条正常记录 + {fake} 条假执行记录")