"""Explainable descriptive analytics; no unsupported forecast claims."""
import numpy as np


def analyze(values):
    if not values:
        return {'count': 0, 'mean': None, 'std': None, 'recommendation': 'Нет операций'}
    sizes = np.asarray(values, dtype=float)
    mean = float(np.mean(sizes))
    return {
        'count': len(values), 'mean': round(mean, 2),
        'std': round(float(np.std(sizes)), 2),
        'recommendation': ('Матрицы крупные: рекомендуется пакетная обработка'
                           if mean > 100 else 'Подходит интерактивная обработка'),
    }
