"""Python 主入口脚本 - 整合所有模块"""
import argparse
import sys
from pathlib import Path
from datetime import datetime

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from data.simulator import generate_simulated_data
from data.loader import load_execution_records, compute_nurse_stats
from engine.composite_detector import CompositeFakeExecutionDetector
from report.cli_reporter import FakeExecutionCLIReport
from report.html_reporter import HTMLFakeExecutionReport


def generate_sample_data(output_dir: str = "data") -> None:
    """生成模拟数据

    Args:
        output_dir: 输出目录
    """
    output_path = Path(output_dir) / "execution_records.csv"
    print(f"生成模拟数据到 {output_path}...")

    normal_count, fake_count = generate_simulated_data(
        normal_count=1000,
        fake_count=200,
        output_path=str(output_path)
    )

    print(f"生成完成：{normal_count} 条正常记录 + {fake_count} 条假执行记录")
    print(f"数据文件：{output_path}")


def run_detection(
    data_path: str,
    output_dir: str = "report_output",
    format: str = "both",
    generate_sample: bool = False
) -> None:
    """运行检测

    Args:
        data_path: 数据文件路径
        output_dir: 输出目录
        format: 输出格式（cli/html/both）
        generate_sample: 如果数据不存在是否生成样本
    """
    # 检查数据文件是否存在
    data_file = Path(data_path)
    if not data_file.exists():
        if generate_sample:
            print(f"数据文件不存在，生成样本数据...")
            generate_sample_data(str(data_file.parent))
        else:
            print(f"错误：数据文件不存在 {data_path}")
            print("使用 --generate-sample 自动生成样本数据")
            sys.exit(1)

    # 加载数据
    print(f"加载数据从 {data_path}...")
    records = load_execution_records(data_path)
    print(f"加载了 {len(records)} 条执行记录")

    # 执行检测
    print("执行假执行检测...")
    detector = CompositeFakeExecutionDetector()
    alerts = detector.detect(records)
    print(f"检测到 {len(alerts)} 条假执行警报")

    # 获取科室统计
    dept_stats = detector.get_dept_stats(alerts)

    # 输出报告
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if format in ("cli", "both"):
        print("\n" + "=" * 60)
        print("CLI 报告")
        print("=" * 60)
        cli_report = FakeExecutionCLIReport(use_color=True)
        cli_report.generate_summary_report(alerts)
        print()
        cli_report.print_alert_table(alerts)

        # 保存文本报告
        cli_output_path = output_path / f"report_{timestamp}.txt"
        with open(cli_output_path, 'w', encoding='utf-8') as f:
            f.write("护理条码执行闭环假执行检测报告\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n")
            f.write(cli_report._generate_summary_text(alerts))
            f.write("\n\n")
            f.write("警报详情:\n")
            f.write("-" * 60 + "\n")
            f.write(cli_report._print_alert_table_text(alerts))

        print(f"\n文本报告已保存到: {cli_output_path}")

    if format in ("html", "both"):
        html_output_path = output_path / f"report_{timestamp}.html"
        print(f"\n生成 HTML 报告到 {html_output_path}...")

        html_report = HTMLFakeExecutionReport()
        html_report.generate_report(alerts, dept_stats, str(html_output_path))

        print(f"HTML 报告已保存到: {html_output_path}")

    print("\n检测完成！")


def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(
        description="护理条码执行闭环假执行检测引擎",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python src/main.py --generate-sample-data
  python src/main.py --data-path data/execution_records.csv
  python src/main.py --data-path data/execution_records.csv --format cli
  python src/main.py --data-path data/execution_records.csv --format html --output-dir report_output
        """
    )

    parser.add_argument(
        "--generate-sample-data",
        action="store_true",
        help="生成模拟数据样本"
    )

    parser.add_argument(
        "--data-path",
        type=str,
        default="data/execution_records.csv",
        help="执行记录数据文件路径 (默认: data/execution_records.csv)"
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="report_output",
        help="报告输出目录 (默认: report_output)"
    )

    parser.add_argument(
        "--format",
        type=str,
        choices=["cli", "html", "both"],
        default="both",
        help="输出格式 (默认: both)"
    )

    args = parser.parse_args()

    if args.generate_sample_data:
        generate_sample_data()
    else:
        run_detection(
            data_path=args.data_path,
            output_dir=args.output_dir,
            format=args.format,
            generate_sample=False
        )


if __name__ == "__main__":
    main()