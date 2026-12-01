from random import Random

from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split


def synthetic_model_examples(seed: int = 42) -> tuple[list[list[float]], list[float]]:
    """Independent invented scenarios with an explicitly simulated target."""
    random = Random(seed)
    features, scores = [], []
    for _ in range(240):
        lease_ratio = random.uniform(0.35, 0.95)
        new_villa_ratio = random.uniform(0, 1)
        proxy = 100 * (0.65 * lease_ratio + 0.35 * new_villa_ratio)
        features.append([lease_ratio, new_villa_ratio])
        scores.append(max(0, min(100, proxy + random.gauss(0, 4))))
    return features, scores


def compare_models() -> dict[str, float]:
    x, y = synthetic_model_examples()
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.25, random_state=42)
    models = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=100, random_state=42),
        "Gradient Boosting": GradientBoostingRegressor(random_state=42),
    }
    return {
        name: float(mean_absolute_error(y_test, model.fit(x_train, y_train).predict(x_test)))
        for name, model in models.items()
    }


if __name__ == "__main__":
    print("MAE on invented scenarios with simulated labels (lower is closer to those labels)")
    for name, mae in compare_models().items():
        print(f"{name}: {mae:.2f}")
