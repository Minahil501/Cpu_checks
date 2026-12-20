import unittest
from unittest.mock import patch

import monitor_cpu


class CpuThresholdTests(unittest.TestCase):
    def test_usage_below_or_equal_to_threshold_does_not_send_email(self):
        for usage in (0.0, 84.99, 85.0):
            with self.subTest(usage=usage):
                with patch.object(monitor_cpu, "measure_cpu_usage", return_value=usage):
                    with patch.object(monitor_cpu, "send_alert") as send_alert:
                        self.assertEqual(monitor_cpu.main([]), 0)
                        send_alert.assert_not_called()

    def test_usage_above_threshold_sends_email(self):
        config = monitor_cpu.EmailConfig(
            "smtp.example.com",
            587,
            "user",
            "password",
            "from@example.com",
            "to@example.com",
            True,
        )
        with patch.object(monitor_cpu, "measure_cpu_usage", return_value=85.01):
            with patch.object(
                monitor_cpu, "load_environment_file", return_value={}
            ):
                with patch.object(
                    monitor_cpu.EmailConfig, "from_environment", return_value=config
                ):
                    with patch.object(monitor_cpu, "send_alert") as send_alert:
                        self.assertEqual(monitor_cpu.main([]), 0)
                        send_alert.assert_called_once_with(85.01, config, 85.0)


if __name__ == "__main__":
    unittest.main()
