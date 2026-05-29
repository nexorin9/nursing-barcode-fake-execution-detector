"""孤立森林异常检测引擎 - 基于批量扫码的异常检测"""
from typing import List, Tuple
import numpy as np

from models import NurseFeatureVector, AlertType, Severity, FakeExecutionAlert


class IsolationForestDetector:
    """孤立森林检测器"""

    def __init__(self, contamination: float = 0.1, n_estimators: int = 100, max_samples: int = 256):
        """初始化孤立森林检测器

        Args:
            contamination: 污染率（异常比例），默认0.1
            n_estimators: 树的数量
            max_samples: 最大样本数
        """
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.max_samples = max_samples
        self._model = None
        self._feature_means: np.ndarray = None
        self._feature_stds: np.ndarray = None

    def _create_model(self):
        """创建孤立森林模型（延迟初始化）"""
        try:
            from sklearn.ensemble import IsolationForest
            self._model = IsolationForest(
                contamination=self.contamination,
                n_estimators=self.n_estimators,
                max_samples=self.max_samples,
                random_state=42
            )
        except ImportError:
            # 如果没有 sklearn，使用简化的基于统计的检测
            self._model = None

    def _normalize_features(self, features: np.ndarray) -> np.ndarray:
        """Z-score 标准化特征

        Args:
            features: 原始特征数组

        Returns:
            标准化后的特征数组
        """
        if self._feature_means is None or self._feature_stds is None:
            return features

        # 避免除以0
        stds = np.where(self._feature_stds == 0, 1.0, self._feature_stds)
        return (features - self._feature_means) / stds

    def fit(self, features_list: List[NurseFeatureVector]) -> 'IsolationForestDetector':
        """训练孤立森林模型

        Args:
            features_list: 特征向量列表

        Returns:
            self
        """
        if not features_list:
            return self

        # 转换为数组
        features_array = np.array([
            [f.exec_per_minute, f.avg_scan_exec_interval, f.exec_interval_std,
             f.batch_scan_frequency, f.impossible_speed_ratio]
            for f in features_list
        ])

        # 计算标准化参数
        self._feature_means = np.mean(features_array, axis=0)
        self._feature_stds = np.std(features_array, axis=0)

        # 标准化
        normalized = self._normalize_features(features_array)

        # 创建并训练模型
        self._create_model()

        if self._model is not None:
            self._model.fit(normalized)

        return self

    def predict(self, features_list: List[NurseFeatureVector]) -> List[Tuple[str, int, float]]:
        """预测异常

        Args:
            features_list: 特征向量列表

        Returns:
            List[(nurse_id, anomaly_label, anomaly_score)]
            anomaly_label: 1=正常, -1=异常
            anomaly_score: 异常程度分数（越高越异常）
        """
        if not features_list:
            return []

        # 转换为数组
        features_array = np.array([
            [f.exec_per_minute, f.avg_scan_exec_interval, f.exec_interval_std,
             f.batch_scan_frequency, f.impossible_speed_ratio]
            for f in features_list
        ])

        # 标准化
        normalized = self._normalize_features(features_array)

        results = []

        if self._model is not None:
            # 使用 IsolationForest 预测
            labels = self._model.predict(normalized)
            scores = self._model.decision_function(normalized)
            # scores 越低越异常，转换为越高越异常
            anomaly_scores = -scores

            for i, feature in enumerate(features_list):
                results.append((feature.nurse_id, labels[i], anomaly_scores[i]))
        else:
            # 降级：使用统计方法检测
            results = self._statistical_detection(features_list, features_array)

        return results

    def _statistical_detection(
        self,
        features_list: List[NurseFeatureVector],
        features_array: np.ndarray
    ) -> List[Tuple[str, int, float]]:
        """统计方法异常检测（无 sklearn 时的降级方案）

        Args:
            features_list: 特征向量列表
            features_array: 特征数组

        Returns:
            List[(nurse_id, anomaly_label, anomaly_score)]
        """
        results = []

        # 计算各特征的统计量
        feature_means = np.mean(features_array, axis=0)
        feature_stds = np.std(features_array, axis=0)

        for i, feature in enumerate(features_list):
            # 计算马氏距离-like 的异常分数
            anomaly_score = 0.0

            # exec_per_minute 异常检测（过高）
            if feature_stds[0] > 0:
                z = (feature.exec_per_minute - feature_means[0]) / feature_stds[0]
                if z > 2:
                    anomaly_score += z

            # avg_scan_exec_interval 异常检测（过低）
            if feature.avg_scan_exec_interval < 60:  # 小于60秒视为可疑
                anomaly_score += (60 - feature.avg_scan_exec_interval) / 30

            # impossible_speed_ratio 异常检测（过高）
            if feature.impossible_speed_ratio > 0.1:
                anomaly_score += feature.impossible_speed_ratio * 5

            # batch_scan_frequency 异常检测（过高）
            if feature.batch_scan_frequency > 0.5:
                anomaly_score += feature.batch_scan_frequency * 3

            # 判定：anomaly_score > 2 为异常
            if anomaly_score > 2:
                label = -1
            else:
                label = 1

            results.append((feature.nurse_id, label, anomaly_score))

        return results


def detect_batch_scan_anomalies(
    features_list: List[NurseFeatureVector],
    contamination: float = 0.1
) -> List[FakeExecutionAlert]:
    """检测批量扫码异常

    Args:
        features_list: 特征向量列表
        contamination: 污染率

    Returns:
        FakeExecutionAlert 列表
    """
    if not features_list:
        return []

    # 训练模型
    detector = IsolationForestDetector(contamination=contamination)
    detector.fit(features_list)

    # 预测
    predictions = detector.predict(features_list)

    # 生成警报
    alerts = []
    for i, (nurse_id, label, score) in enumerate(predictions):
        if label == -1:  # 异常
            feature = features_list[i]

            # 判断异常类型
            if feature.impossible_speed_ratio > 0.3:
                alert_type = AlertType.IMPOSSIBLE_SPEED
                severity = Severity.HIGH if feature.impossible_speed_ratio > 0.5 else Severity.MEDIUM
            elif feature.batch_scan_frequency > 1.0:
                alert_type = AlertType.BATCH_SCAN
                severity = Severity.HIGH if feature.batch_scan_frequency > 2.0 else Severity.MEDIUM
            else:
                alert_type = AlertType.SUSPICIOUS_PATTERN
                severity = Severity.MEDIUM

            # 严重程度根据分数调整
            if score > 5:
                severity = Severity.CRITICAL
            elif score > 3:
                severity = Severity.HIGH

            alert = FakeExecutionAlert(
                nurse_id=nurse_id,
                dept_name=feature.dept_name,
                alert_type=alert_type,
                severity=severity,
                evidence={
                    "anomaly_score": float(score),
                    "exec_per_minute": feature.exec_per_minute,
                    "avg_scan_exec_interval": feature.avg_scan_exec_interval,
                    "batch_scan_frequency": feature.batch_scan_frequency,
                    "impossible_speed_ratio": feature.impossible_speed_ratio,
                },
                details=(
                    f"执行速率:{feature.exec_per_minute:.2f}条/分钟, "
                    f"平均间隔:{feature.avg_scan_exec_interval:.1f}秒, "
                    f"批量扫码频率:{feature.batch_scan_frequency:.2f}次/小时, "
                    f"不可能速度占比:{feature.impossible_speed_ratio:.2%}"
                )
            )
            alerts.append(alert)

    return alerts


if __name__ == "__main__":
    # 简单测试
    from models import NurseFeatureVector

    test_features = [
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

    print("Testing IsolationForestDetector...")
    detector = IsolationForestDetector(contamination=0.3)
    detector.fit(test_features)

    predictions = detector.predict(test_features)
    print(f"Predictions: {predictions}")

    alerts = detect_batch_scan_anomalies(test_features)
    print(f"Alerts generated: {len(alerts)}")
    for alert in alerts:
        print(f"  - {alert.nurse_id}: {alert.alert_type.value} ({alert.severity.value})")

    print("IsolationForestDetector test completed!")