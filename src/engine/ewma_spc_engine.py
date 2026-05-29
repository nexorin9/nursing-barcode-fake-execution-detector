"""EWMA 控制图引擎 - 基于指数加权移动平均的统计过程控制"""
from typing import List, Tuple, Optional
import math


class EWMAControlChart:
    """EWMA 控制图"""

    def __init__(
        self,
        lambda_: float = 0.3,
        control_limit_multiplier: float = 3.0,
        target: Optional[float] = None
    ):
        """初始化 EWMA 控制图

        Args:
            lambda_: EWMA 平滑系数 (0 < lambda_ <= 1)，越小对历史数据越敏感
            control_limit_multiplier: 控制限倍数（默认3σ）
            target: 目标值（历史均值），如果为 None 则从训练数据计算
        """
        self.lambda_ = lambda_
        self.control_limit_multiplier = control_limit_multiplier
        self.target = target
        self.mu0: float = 0.0  # 历史均值
        self.sigma0: float = 0.0  # 历史标准差
        self.ewma_value: float = 0.0  # 当前 EWMA 值
        self.is_fitted: bool = False

    def fit(self, historical_intervals: List[float]) -> 'EWMAControlChart':
        """训练 EWMA 基线

        Args:
            historical_intervals: 历史执行间隔列表

        Returns:
            self
        """
        if not historical_intervals:
            return self

        # 计算历史均值和标准差
        n = len(historical_intervals)
        self.mu0 = sum(historical_intervals) / n

        # 样本标准差（使用 n-1 分母）
        if n > 1:
            variance = sum((x - self.mu0) ** 2 for x in historical_intervals) / (n - 1)
            self.sigma0 = math.sqrt(variance)
        else:
            self.sigma0 = 0.0

        # 如果没有指定 target，使用历史均值
        if self.target is None:
            self.target = self.mu0

        # 初始化 EWMA 值为目标值
        self.ewma_value = self.target
        self.is_fitted = True

        return self

    def _calculate_control_limit(self, n: int) -> float:
        """计算控制限

        Args:
            n: 样本数量

        Returns:
            控制限（半宽度）
        """
        # EWMA 控制限公式：L * sigma * sqrt(lambda / (2 - lambda))
        # 其中 L 是 control_limit_multiplier
        factor = math.sqrt(self.lambda_ / (2 - self.lambda_))
        return self.control_limit_multiplier * self.sigma0 * factor

    def detect(self, interval: float) -> Tuple[bool, float, float]:
        """检测单点是否异常

        Args:
            interval: 执行间隔

        Returns:
            (is_anomaly, ewma_value, control_limit)
            is_anomaly: 是否异常
            ewma_value: 当前 EWMA 值
            control_limit: 当前控制限
        """
        if not self.is_fitted:
            return False, interval, 0.0

        # 更新 EWMA 值
        self.ewma_value = self.lambda_ * interval + (1 - self.lambda_) * self.ewma_value

        # 计算控制限
        # 控制限随时间逐渐收紧（样本量增加）
        control_limit = self._calculate_control_limit(1)  # 简化版

        # 判断是否超出控制限
        ucl = self.mu0 + control_limit
        lcl = self.mu0 - control_limit

        is_anomaly = self.ewma_value > ucl or self.ewma_value < lcl

        return is_anomaly, self.ewma_value, control_limit

    def detect_series(self, intervals_series: List[float]) -> List[Tuple[bool, float, float]]:
        """检测整段时间序列

        Args:
            intervals_series: 执行间隔时间序列

        Returns:
            List[(is_anomaly, ewma_value, control_limit)]
        """
        if not self.is_fitted:
            # 如果没有训练，使用单点模式
            return [(False, v, 0.0) for v in intervals_series]

        results = []
        self.ewma_value = self.mu0  # 重置 EWMA 值

        for i, interval in enumerate(intervals_series):
            # 更新 EWMA 值
            self.ewma_value = self.lambda_ * interval + (1 - self.lambda_) * self.ewma_value

            # 计算控制限（随样本量增加而逐渐收紧）
            n = min(i + 1, 100)  # 最多到 100 个样本
            control_limit = self._calculate_control_limit(n)

            # 判断是否超出控制限
            ucl = self.mu0 + control_limit
            lcl = self.mu0 - control_limit

            is_anomaly = self.ewma_value > ucl or self.ewma_value < lcl

            results.append((is_anomaly, self.ewma_value, control_limit))

        return results

    def detect_anomaly_points(
        self,
        intervals_series: List[float]
    ) -> List[Tuple[int, float, float, float]]:
        """检测异常点

        Args:
            intervals_series: 执行间隔时间序列

        Returns:
            List[(index, interval, ewma_value, control_limit)]
            index: 异常点在序列中的索引
            interval: 原始间隔值
            ewma_value: 异常时的 EWMA 值
            control_limit: 当时的控制限
        """
        results = self.detect_series(intervals_series)

        anomalies = []
        for i, (is_anomaly, ewma_value, control_limit) in enumerate(results):
            if is_anomaly:
                anomalies.append((i, intervals_series[i], ewma_value, control_limit))

        return anomalies


def detect_ewma_anomalies(
    historical_intervals: List[float],
    new_intervals: List[float],
    lambda_: float = 0.3
) -> List[Tuple[int, float, float, float]]:
    """使用 EWMA 控制图检测执行间隔异常

    Args:
        historical_intervals: 历史执行间隔（用于训练基线）
        new_intervals: 新的执行间隔序列（待检测）
        lambda_: EWMA 平滑系数

    Returns:
        List[(index, interval, ewma_value, control_limit)]
    """
    chart = EWMAControlChart(lambda_=lambda_)
    chart.fit(historical_intervals)

    return chart.detect_anomaly_points(new_intervals)


def detect_interval_series_anomalies(
    intervals_series: List[float],
    lambda_: float = 0.3,
    contamination: float = 0.1
) -> List[int]:
    """检测执行间隔序列中的异常

    基于 EWMA 控制图的异常检测，返回异常点索引

    Args:
        intervals_series: 执行间隔时间序列
        lambda_: EWMA 平滑系数
        contamination: 预期的异常比例

    Returns:
        List[异常点索引]
    """
    if len(intervals_series) < 10:
        # 数据太少，使用简单阈值法
        anomalies = []
        threshold = 30  # 30秒以下视为异常
        for i, interval in enumerate(intervals_series):
            if interval < threshold:
                anomalies.append(i)
        return anomalies

    # 使用 EWMA 检测
    chart = EWMAControlChart(lambda_=lambda_)
    chart.fit(intervals_series[:len(intervals_series) // 2])  # 用前半部分训练

    # 检测后半部分
    new_intervals = intervals_series[len(intervals_series) // 2:]
    anomaly_indices = []

    for i, (is_anomaly, _, _) in enumerate(chart.detect_series(new_intervals)):
        if is_anomaly:
            anomaly_indices.append(len(intervals_series) // 2 + i)

    return anomaly_indices


if __name__ == "__main__":
    # 简单测试
    print("Testing EWMA Control Chart...")

    # 正常间隔：120秒 ± 20秒
    normal_intervals = [120 + (i % 5 - 2) * 5 for i in range(50)]

    # 添加异常：几个间隔突然变小
    test_intervals = normal_intervals + [30, 25, 20, 120, 115, 30, 28]

    chart = EWMAControlChart(lambda_=0.3)
    chart.fit(normal_intervals)

    print(f"Baseline: mu0={chart.mu0:.2f}, sigma0={chart.sigma0:.2f}")

    # 检测异常
    anomaly_points = chart.detect_anomaly_points(test_intervals[50:])
    print(f"Detected {len(anomaly_points)} anomaly points")
    for idx, interval, ewma, ctrl in anomaly_points:
        print(f"  Index {idx}: interval={interval:.1f}s, EWMA={ewma:.2f}, control_limit={ctrl:.2f}")

    # 测试 detect_interval_series_anomalies
    anomalies = detect_interval_series_anomalies(test_intervals)
    print(f"detect_interval_series_anomalies found: {anomalies}")

    print("EWMA Control Chart test completed!")