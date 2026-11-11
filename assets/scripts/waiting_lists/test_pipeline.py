"""Offline regression checks for waiting-list startup and unknown counts."""

import subprocess
import sys
import unittest
from pathlib import Path

import pandas as pd

import pipeline as waiting


class WaitingListPipelineTests(unittest.TestCase):
    def diagnostic_frame(self):
        return pd.DataFrame({
            "quarter_ending": [pd.Timestamp("2025-12-31")],
            "hsc_trust": ["Belfast"], "diagnostic_service": ["Example"],
            "category": ["Example"], "source_system": ["encompass"],
            **{column: [20] for column, _, _ in waiting.DIAGNOSTIC_BAND_SPECS},
        })

    def completeness(self, frame):
        ids = ["quarter_ending", "hsc_trust", "diagnostic_service", "category"]
        melted = waiting.melt_wait_bands_only(frame, ids)
        grouped = waiting.grouped_bands(melted, ids, "diagnostic_encompass")
        flags = waiting.strict_disagg_completeness(
            grouped, "encompass", waiting.REQUIRED_BANDS_BY_DOMAIN["diagnostic"]
        )
        return melted, grouped, flags

    def test_import_succeeds_in_a_fresh_python_process(self):
        script = str(Path(waiting.__file__).resolve())
        result = subprocess.run(
            [sys.executable, "-B", "-c", "import runpy; runpy.run_path(" + repr(script) + ")"],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_missing_and_unparseable_counts_remain_incomplete(self):
        for value in (pd.NA, "suppressed"):
            with self.subTest(value=str(value)):
                frame = self.diagnostic_frame()
                frame["w_0_6"] = value
                cleaned = waiting.add_diagnostic_interpolated_median(frame, "diagnostic_encompass")
                self.assertTrue(cleaned["w_0_6"].isna().all())
                for column in ("diag_total", "diag_median_weeks", "diag_p95_weeks"):
                    self.assertTrue(cleaned[column].isna().all())
                melted, grouped, flags = self.completeness(cleaned)
                self.assertTrue(melted.loc[melted["wait_in_weeks"].eq("w_0_6"), "unseen_patients"].isna().all())
                self.assertTrue(grouped.loc[grouped["grouped_wait_band"].eq("0-6"), "unseen_patients"].isna().all())
                self.assertEqual(flags["encompass"].tolist(), ["incomplete"])

    def test_reported_zero_is_known_and_complete(self):
        frame = self.diagnostic_frame()
        frame["w_0_6"] = 0
        cleaned = waiting.add_diagnostic_interpolated_median(frame, "diagnostic_encompass")
        self.assertEqual(cleaned["diag_total"].iloc[0], 20 * (len(waiting.DIAGNOSTIC_BAND_SPECS) - 1))
        self.assertTrue(cleaned["diag_median_weeks"].notna().all())
        self.assertEqual(self.completeness(cleaned)[2]["encompass"].tolist(), ["complete"])

    def test_partial_group_does_not_hide_an_unknown_contributor(self):
        frame = pd.concat([self.diagnostic_frame()] * 2, ignore_index=True)
        frame["w_0_6"] = pd.Series([20, pd.NA], dtype="Int64")
        _, grouped, flags = self.completeness(frame)
        self.assertTrue(grouped.loc[grouped["grouped_wait_band"].eq("0-6"), "unseen_patients"].isna().all())
        self.assertEqual(flags["encompass"].tolist(), ["incomplete"])
        diagnostic = waiting.build_diagnostic_quantiles_table(frame, ["quarter_ending", "hsc_trust"], "trust")
        self.assertTrue(diagnostic["diag_total"].isna().all())
        unified = waiting.build_interpolated_quantiles_unified({"diagnostic_encompass": frame})
        self.assertTrue(unified["interp_unseen_patients"].isna().all())
        self.assertTrue(unified["interp_p95_weeks"].isna().all())

    def test_generic_quantiles_require_known_counts(self):
        specs = waiting.OUTPATIENT_BAND_SPECS
        frame = pd.DataFrame({column: [20] for column, _, _ in specs})
        frame[specs[0][0]] = pd.NA
        result = waiting.add_interpolated_quantiles_from_band_specs(
            frame, specs, total_col="total", median_col="median", p95_col="p95"
        )
        self.assertTrue(result[["total", "median", "p95"]].isna().all().all())

    def test_alternative_interval_schemas_do_not_create_unknown_counts(self):
        alternatives = {"w_6_13", "w_26_52", "w_78_plus"}
        fine = {column: [20] for column, _, _ in waiting.INPATIENT_BAND_SPECS
                if column not in alternatives}
        coarse = {column: [20] for column, _, _ in waiting.INPATIENT_BAND_SPECS
                  if column not in {"w_6_9", "w_9_13", "w_26_36", "w_36_52",
                                    "w_78_91", "w_91_104", "w_104_plus"}}
        frames = {}
        for name, bands, quarter in [("inpatients_day_pre_encompass", coarse, "2023-09-30"),
                                      ("inpatients_day_encompass", fine, "2025-12-31")]:
            frames[name] = pd.DataFrame({
                **bands, "quarter_ending": [pd.Timestamp(quarter)],
                "hsc_trust": ["Belfast"], "specialty": ["cardiology"],
                "source_system": ["pre_encompass" if "pre_" in name else "encompass"],
            })
        date, specialty = waiting.build_interpolated_summary_tables(frames)
        for result in (date, specialty, waiting.build_interpolated_quantiles_unified(frames)):
            self.assertEqual(len(result), 2)
            self.assertEqual(set(result["interp_unseen_patients"]), {20 * len(coarse), 20 * len(fine)})
            self.assertTrue(result["interp_median_weeks"].notna().all())
        frames["inpatients_day_encompass"]["w_0_6"] = pd.NA
        result = waiting.build_interpolated_quantiles_unified(frames)
        self.assertTrue(result.loc[result["source_system"].eq("encompass"), "interp_unseen_patients"].isna().all())
        self.assertTrue(result.loc[result["source_system"].eq("pre_encompass"), "interp_unseen_patients"].notna().all())

    def test_cleaning_keeps_an_entirely_unknown_source_band(self):
        frame = self.diagnostic_frame()
        frame["w_0_6"] = pd.NA
        cleaned = waiting.clean_dupes_and_nans(frame, "diagnostic_encompass")
        self.assertIn("w_0_6", cleaned.columns)
        self.assertTrue(cleaned["w_0_6"].isna().all())

    def test_date_and_specialty_summaries_preserve_unknown_counts(self):
        frame = pd.DataFrame({
            "quarter_ending": [pd.Timestamp("2025-12-31")] * 2,
            "hsc_trust": ["Belfast"] * 2, "specialty": ["cardiology"] * 2,
            "source_system": ["encompass"] * 2,
            **{column: pd.Series([20, 20], dtype="Int64") for column, _, _ in waiting.INPATIENT_BAND_SPECS},
        })
        frame.loc[1, waiting.INPATIENT_BAND_SPECS[0][0]] = pd.NA
        date, specialty = waiting.build_interpolated_summary_tables({"inpatients_day_encompass": frame})
        for result in (date, specialty):
            self.assertFalse(result.empty)
            self.assertTrue(result["interp_unseen_patients"].isna().all())
            self.assertTrue(result["interp_median_weeks"].isna().all())

    def test_target_shares_do_not_use_partial_denominators(self):
        frame = pd.DataFrame({
            "quarter_ending": [pd.Timestamp("2025-12-31")] * 2,
            "domain": ["inpatients_day"] * 2, "hsc_trust_reporting": ["Belfast"] * 2,
            "source_system": ["encompass"] * 2, "specialty": ["cardiology"] * 2,
            "specialty_simplified": ["Cardiology"] * 2,
            waiting.TARGETS_COLUMN_NAME: ["green", "red_alert"],
            "unseen_patients": pd.Series([20, pd.NA], dtype="Int64"),
        })
        for builder in (waiting.build_summary_by_specialty_targets, waiting.build_summary_by_specialty_targets_raw):
            with self.subTest(builder=builder.__name__):
                result = builder(frame)
                self.assertTrue(result["specialty_total_unseen"].isna().all())
                self.assertTrue(result["target_share_within_specialty"].isna().all())
                known = frame.copy()
                known["unseen_patients"] = pd.Series([20, 0], dtype="Int64")
                result = builder(known)
                self.assertEqual(set(result["specialty_total_unseen"]), {20})
                self.assertEqual(set(result["target_share_within_specialty"]), {0.0, 1.0})


if __name__ == "__main__":
    unittest.main()
