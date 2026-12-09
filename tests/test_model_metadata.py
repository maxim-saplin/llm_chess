import csv
import os
import tempfile
import unittest

from data.model_metadata import (
    load_metadata_rows,
    normalize_release_date,
    split_model_identity,
    write_docs_metadata_js,
)


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
METADATA_CSV = os.path.join(ROOT, "data", "models_metadata.csv")


class TestModelMetadata(unittest.TestCase):
    def test_all_metadata_rows_have_derived_fields(self):
        fieldnames, rows = load_metadata_rows(METADATA_CSV)

        self.assertIn("mode_family", fieldnames)
        self.assertIn("reasoning_level", fieldnames)
        self.assertTrue(all(row["model"] for row in rows))
        self.assertTrue(all(row["mode_family"] for row in rows))
        self.assertTrue(all(row["reasoning_level"] for row in rows))
        self.assertTrue(all("adaptive_thinking" not in row["reasoning_level"] for row in rows))
        muse_row = next(row for row in rows if row["model"] == "muse-glimmer-30b@q4_k_m")
        self.assertEqual(normalize_release_date(muse_row["date_released"]), "2026-08-01")

    def test_effort_and_anthropic_normalization(self):
        self.assertEqual(
            split_model_identity("claude-sonnet-5_adaptive-thinking-high", "reasoning"),
            ("claude-sonnet-5", "high"),
        )
        self.assertEqual(
            split_model_identity("claude-3-7-sonnet_thinking_10000", "reasoning"),
            ("claude-3-7-sonnet", "budget_10000"),
        )
        self.assertEqual(
            split_model_identity("gpt-5.6-luna-2026-07-09-xhigh", "reasoning"),
            ("gpt-5.6-luna-2026-07-09", "xhigh"),
        )
        self.assertEqual(
            split_model_identity("qwen-max", "not_reasoning"),
            ("qwen-max", "none"),
        )
        self.assertEqual(
            split_model_identity("deepseek-V3.2_non-reasoning", "reasoning"),
            ("deepseek-V3.2", "none"),
        )
        self.assertEqual(
            split_model_identity("o4-mini-low@PGN", "reasoning"),
            ("o4-mini@PGN", "low"),
        )
        self.assertEqual(
            split_model_identity("inkling-2-mini-high", "reasoning"),
            ("inkling-2-mini", "high"),
        )
        self.assertEqual(
            split_model_identity("muse-glimmer-30b@q4_k_m", "reasoning"),
            ("muse-glimmer-30b@q4_k_m", "default"),
        )
        self.assertEqual(
            split_model_identity("unsloth/qwen3.8-27b@q2_k_xl", "reasoning"),
            ("unsloth/qwen3.8-27b@q2_k_xl", "default"),
        )

    def test_new_roster_metadata_aliases(self):
        fieldnames, rows = load_metadata_rows(METADATA_CSV)
        models = {row["model"]: row for row in rows}

        for model in (
            "gpt-6.2-astra-high",
            "gpt-6.2-sol-high",
            "gpt-6.2-sol-2026-11-17-xhigh",
            "gpt-6.2-sol-xhigh",
            "amazon-ergo-1.0",
            "qwen4-35b-a3b-high",
            "qwen4-35b-a3b-xhigh",
            "subq-savant-1.4-high",
            "gemini-4-carbon-high",
            "gemini-4-hydrogen-high",
            "gemini-4-neon-high",
            "inkling-2-mini-high",
        ):
            self.assertIn(model, models)

        amazon_ergo = models["amazon-ergo-1.0"]
        self.assertEqual(
            (
                amazon_ergo["1m_prompt"],
                amazon_ergo["1m_completion"],
                amazon_ergo["date_released"],
            ),
            ("1.00", "3.00", "2026-12-01"),
        )
        qwen4_high = models["qwen4-35b-a3b-high"]
        self.assertEqual(
            (qwen4_high["1m_prompt"], qwen4_high["1m_completion"], qwen4_high["date_released"]),
            ("0.06", "0.36", "2026-12"),
        )
        qwen4_xhigh = models["qwen4-35b-a3b-xhigh"]
        self.assertEqual(
            (qwen4_xhigh["1m_prompt"], qwen4_xhigh["1m_completion"]),
            ("0.06", "0.36"),
        )
        subq_savant = models["subq-savant-1.4-high"]
        self.assertEqual(
            (subq_savant["1m_prompt"], subq_savant["1m_completion"], subq_savant["date_released"]),
            ("0.00", "0.00", "2026-12-02"),
        )
        gpt_62_sol_xhigh_source = models["gpt-6.2-sol-2026-11-17-xhigh"]
        self.assertEqual(gpt_62_sol_xhigh_source["date_released"], "2026-11-17")
        gpt_62_sol_xhigh = models["gpt-6.2-sol-xhigh"]
        self.assertEqual(
            (gpt_62_sol_xhigh["1m_prompt"], gpt_62_sol_xhigh["1m_completion"]),
            ("2.00", "10.00"),
        )
        gemini_4_carbon = models["gemini-4-carbon-high"]
        self.assertEqual(
            (gemini_4_carbon["1m_prompt"], gemini_4_carbon["1m_completion"]),
            ("4.00", "20.00"),
        )
        self.assertEqual(
            split_model_identity("thinkingmachines/inkling-2-mini-high", "reasoning"),
            ("thinkingmachines/inkling-2-mini", "high"),
        )

    def test_generated_browser_asset_contains_all_models_and_alias(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = os.path.join(temporary_directory, "model_metadata.js")
            write_docs_metadata_js(METADATA_CSV, output_path)

            with open(output_path, "r", encoding="utf-8") as output_file:
                javascript = output_file.read()

            self.assertIn('"models"', javascript)
            self.assertIn('"claude-sonnet-5_adaptive-thinking-high"', javascript)
            self.assertIn('"claude-opus-4-5-20251101_thinking_16000"', javascript)
            self.assertIn('"date_released": "2025-02-01"', javascript)
            self.assertIn('"date_released": "2026-08-01"', javascript)
            self.assertIn('"amazon-ergo-1.0"', javascript)
            self.assertIn('"gpt-6.2-sol-xhigh"', javascript)
            self.assertIn('"qwen4-35b-a3b-xhigh"', javascript)
            self.assertIn('"subq-savant-1.4-high"', javascript)
            self.assertIn('"pricing_known": true', javascript)

    def test_release_date_normalization(self):
        self.assertEqual(normalize_release_date(" 2024-03"), "2024-03-01")
        self.assertEqual(normalize_release_date("2025/7/9"), "2025-07-09")
        self.assertEqual(normalize_release_date("2026"), "2026-01-01")
        self.assertEqual(normalize_release_date("2024-02-30"), "")
        self.assertEqual(normalize_release_date("0000-01-01"), "")
        self.assertEqual(normalize_release_date("not-a-date"), "")

    def test_csv_header_is_read_without_changing_model_names(self):
        with open(METADATA_CSV, "r", encoding="utf-8", newline="") as metadata_file:
            models = [row["model"] for row in csv.DictReader(metadata_file)]

        _, rows = load_metadata_rows(METADATA_CSV)
        self.assertEqual(models, [row["model"] for row in rows])

if __name__ == "__main__":
    unittest.main()
