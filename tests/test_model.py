from __future__ import annotations

import unittest

import numpy as np

from src.data import load_houses, prepare_split
from src.linear_regression import (
    fit_gradient_descent,
    fit_ols,
    metrics,
    prediction_interval,
)


class LinearRegressionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_houses()
        cls.prep = prepare_split(cls.rows, clean=True, impute="median")
        cls.gd = fit_gradient_descent(
            cls.prep.x_train, cls.prep.y_train, learning_rate=0.1, epochs=500
        )
        cls.ols = fit_ols(cls.prep.x_train, cls.prep.y_train)

    def test_data_shapes_and_split(self):
        self.assertEqual(len(self.rows), 30)
        self.assertEqual(self.prep.n_train, 23)
        self.assertEqual(self.prep.n_test, 6)
        self.assertEqual(self.prep.median_area, 98.1)
        self.assertTrue(any(row["imputed"] for row in self.prep.train_rows))

    def test_gd_matches_closed_form(self):
        self.assertAlmostEqual(self.gd.slope, self.ols.slope, places=3)
        self.assertAlmostEqual(self.gd.intercept, self.ols.intercept, places=2)
        diff = np.max(np.abs(self.gd.predict(self.prep.x_train) - self.ols.predict(self.prep.x_train)))
        self.assertLess(diff, 1e-4)

    def test_metrics_on_perfect_prediction(self):
        result = metrics([1, 2, 3], [1, 2, 3])
        self.assertAlmostEqual(result["rmse"], 0.0)
        self.assertAlmostEqual(result["r2"], 1.0)

    def test_prediction_interval_contains_estimate(self):
        interval = prediction_interval(
            self.gd, self.prep.x_train, self.prep.y_train, x_new=96.0
        )
        self.assertLess(interval["lower"], interval["estimate"])
        self.assertGreater(interval["upper"], interval["estimate"])
        self.assertAlmostEqual(interval["estimate"], 230.12, places=1)
        self.assertAlmostEqual(interval["t"], 1.721, places=3)

    def test_outlier_lifts_the_line(self):
        dirty = prepare_split(self.rows, clean=False, impute="median")
        dirty_model = fit_gradient_descent(
            dirty.x_train, dirty.y_train, learning_rate=0.1, epochs=500
        )
        self.assertGreater(dirty_model.slope, self.gd.slope)
        self.assertGreater(dirty_model.predict(96.0), self.gd.predict(96.0) + 10)

    def test_drop_missing_row(self):
        dropped = prepare_split(self.rows, clean=True, impute="drop")
        self.assertEqual(dropped.n_train, 22)
        self.assertEqual(dropped.n_test, 6)
        self.assertFalse(any(row["imputed"] for row in dropped.train_rows))


if __name__ == "__main__":
    unittest.main()
