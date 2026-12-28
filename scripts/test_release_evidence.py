"""Negative controls for the release review. No network access."""
import json
import unittest

import release_evidence as review


class Evidence(unittest.TestCase):
    def setUp(self):
        self.data = review.read()
        self.gates = self.data["gates"]

    def test_all_gates_and_dates(self):
        self.assertEqual(sum(review.validate(self.data).values()), 12)
        for mutate in (lambda d: d["gates"].pop(),
                       lambda d: d["gates"][1].update(id=1),
                       lambda d: d.update(next_review=d["review_date"]),
                       lambda d: d["gates"][0].update(owner=""),
                       lambda d: d["gates"][1].update(rerun=" ")):
            data = review.read()
            mutate(data)
            with self.assertRaises(ValueError):
                review.validate(data)

    def test_exact_reference(self):
        self.data["sources"]["B03"]["url"] = "https://github.com/tuxbuddy/manage-plugins/blob/main/doc.md"
        with self.assertRaisesRegex(ValueError, "pin"):
            review.validate(self.data)

    def test_reject_duplicate_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            json.loads('{"status": 1, "status": 2}', object_pairs_hook=review.unique)

    def test_ratio_integrity(self):
        for n, d in [(False, 10), (1, True), (0.5, 2), (1, 0), (4, 3), (-1, 4), (None, None)]:
            with self.subTest(n=n, d=d), self.assertRaises(ValueError):
                review.evaluate([dict(name="x", numerator=n, denominator=d, rule="all")])

    def test_no_unmeasured_pass(self):
        obs = dict(name="sample", numerator=1, denominator=2, rule="observe")
        missing = dict(name="unknown", numerator=None, denominator=None, rule="missing", reason="no host")
        failed = dict(name="duplicate", numerator=1, denominator=2, rule="zero")
        self.assertEqual(review.evaluate([obs, missing]), "缺证据")
        self.assertEqual(review.evaluate([obs, missing, failed]), "失败")
        for metrics in ([obs], [dict(missing, reason="")], [dict(missing, numerator=0)],
                        [dict(obs, rule="skip")], [failed, failed], []):
            with self.assertRaises(ValueError):
                review.evaluate(metrics)

    def test_reject_upgrading_a_failure(self):
        self.gates[0]["status"] = "通过"
        with self.assertRaisesRegex(ValueError, "measurements"):
            review.validate(self.data)

    def test_green_is_review_only(self):
        for g in self.gates:
            g.update(metrics=[dict(name="x", rule="all", numerator=1, denominator=1)], status="通过")
        self.data["decision"] = "待组织评审"
        self.assertEqual(review.validate(self.data)["通过"], 12)
        self.data["decision"] = "批准发布"
        with self.assertRaisesRegex(ValueError, "decision"):
            review.validate(self.data)

    def test_preserve_human_notes(self):
        text = f"intro\n{review.START}\nold\n{review.END}\ntail"
        revised = review.replace(text, self.data)
        self.assertTrue(revised.startswith("intro\n") and revised.endswith("\ntail"))
        self.assertEqual(revised, review.replace(revised, self.data))
        for broken in ("", text + text, review.END + review.START):
            with self.assertRaisesRegex(ValueError, "section"):
                review.replace(broken, self.data)


if __name__ == "__main__":
    unittest.main()
