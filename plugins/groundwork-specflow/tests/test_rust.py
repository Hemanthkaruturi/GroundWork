"""Rust is read like Python, JS/TS and Go: its `use` paths drive the layout rules, the code map and the after-edit
list of importers (STANDARD.md §5f, §5g)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import groundwork_codemap as M
import groundwork_deps as DP
import groundwork_layout as L
import groundwork_quality as Q
from test_flow import Base, ca, git_init
from test_layout import StandardRules


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


CARGO = (
    '[package]\nname = "shop-api"\nversion = "0.1.0"\n\n[dependencies]\naxum = "0.7"\n'
)


class Reading(unittest.TestCase):
    def specs(self, text):
        return [s for s, _line, _lv in L.imports(text, "rs")]

    def test_use_trees_extern_crates_and_written_out_paths(self):
        text = (
            "use crate::db::{self, models::{User, Post as P}};\n"
            "pub(crate) use std::collections::HashMap;\n"
            "use ::reqwest::Client;\n"
            "extern crate serde;\n"
            "fn f() {\n"
            "    crate::core::rules::check(1);\n"
            "    aws_sdk_s3::Client::new();\n"
            "    Vec::<u8>::new();\n"
            "    Ordering::Less;\n"
            "}\n"
        )
        self.assertEqual(
            self.specs(text),
            [
                "crate::db",
                "crate::db::models::User",
                "crate::db::models::Post",
                "std::collections::HashMap",
                "reqwest::Client",
                "serde",
                "crate::core::rules::check",
                "aws_sdk_s3::Client::new",
            ],
        )

    def test_super_inside_an_inline_test_module_is_the_file_itself(self):
        text = "use super::config;\n#[cfg(test)]\nmod tests {\n    use super::*;\n    use super::super::x;\n}\n"
        self.assertEqual(self.specs(text), ["super::config", "self", "super::x"])

    def test_outside_crates(self):
        self.assertEqual(
            L.external("reqwest::Client", "rs"), ("reqwest", {"connectors"})
        )
        self.assertEqual(L.external("aws_sdk_s3::Client", "rs")[0], "aws_sdk_s3")
        self.assertEqual(
            L.external("tonic::transport", "rs"),
            ("tonic", {"connectors", "entrypoints"}),
        )
        self.assertIsNone(L.external("serde::Deserialize", "rs"))
        self.assertIsNone(L.external("crate::reqwest", "rs"))
        self.assertEqual(M.category("aws_sdk_sqs"), "cloud")
        self.assertEqual(M.category("sqlx"), "database")

    def test_where_a_path_points(self):
        repo = Path(
            self.id()
        )  # never touched: only Cargo.toml lookups, which find nothing
        self.assertEqual(L.rs_target(repo, "src/a/b.rs", "super::c::f"), "src/a/c/f")
        self.assertEqual(L.rs_target(repo, "src/a/mod.rs", "self::b"), "src/a/b")
        self.assertEqual(
            L.rs_target(repo, "src/a/b.rs", "self::inner"), "src/a/b/inner"
        )
        self.assertIsNone(L.rs_target(repo, "src/a/b.rs", "crate::x"))  # no Cargo.toml
        self.assertEqual(L.rs_module_path("src/a/mod.rs"), "src/a")
        self.assertEqual(L.rs_module_path("src/a/b.rs"), "src/a/b")
        self.assertIsNone(L.rs_module_path("src/lib.rs"))
        self.assertIsNone(L.rs_module_path("src/bin/tool.rs"))

    def test_tests_and_benches(self):
        self.assertTrue(L.is_test("tests/api.rs"))
        self.assertTrue(L.is_test("src/db/tests.rs"))
        self.assertTrue(L.is_test("benches/load.rs"))
        self.assertFalse(L.is_test("src/db/testing_support.rs"))


class CratePaths(Base):
    def setUp(self):
        super().setUp()
        self.repo = self.root / "repo"
        git_init(self.repo)
        write(self.repo, "Cargo.toml", CARGO)

    def test_crate_package_and_binary_paths(self):
        t = lambda src, spec: L.rs_target(self.repo, src, spec)
        self.assertEqual(t("src/a/b.rs", "crate::core::rules"), "src/core/rules")
        self.assertEqual(t("tests/api.rs", "shop_api::core::rules"), "src/core/rules")
        self.assertEqual(t("src/main.rs", "shop_api::db"), "src/db")
        self.assertEqual(t("src/bin/tool.rs", "crate::args"), "src/bin/args")
        self.assertIsNone(t("src/a.rs", "serde::Serialize"))
        write(self.repo, "crates/pay/Cargo.toml", '[package]\nname = "pay"\n')
        self.assertEqual(t("crates/pay/src/x.rs", "crate::y"), "crates/pay/src/y")


class Importers(Base):
    def setUp(self):
        super().setUp()
        self.repo = self.root / "repo"
        git_init(self.repo)
        write(self.repo, "Cargo.toml", CARGO)
        write(self.repo, "src/lib.rs", "pub mod billing;\npub mod api;\n")
        write(self.repo, "src/billing/mod.rs", "pub mod invoice;\npub mod refunds;\n")
        write(self.repo, "src/billing/invoice.rs", "pub fn total() -> u32 { 1 }\n")
        write(self.repo, "src/billing/refunds.rs", "use super::invoice::total;\n")
        write(
            self.repo,
            "src/api.rs",
            "pub fn get() { crate::billing::invoice::total(); }\n",
        )
        write(self.repo, "src/report.rs", "use crate::billing::{self, refunds};\n")
        write(self.repo, "tests/billing.rs", "use shop_api::billing::invoice;\n")

    def test_who_uses_a_module(self):
        self.assertEqual(
            DP.importers(self.repo, "src/billing/invoice.rs")[0],
            ["src/api.rs", "src/billing/refunds.rs", "tests/billing.rs"],
        )

    def test_a_path_into_a_child_module_is_not_a_use_of_the_parent(self):
        # report.rs names `billing` itself (crate::billing) and its child refunds
        self.assertEqual(
            DP.importers(self.repo, "src/billing/mod.rs")[0], ["src/report.rs"]
        )

    def test_a_crate_root_lists_nothing(self):
        self.assertEqual(DP.importers(self.repo, "src/lib.rs"), ([], True))

    def test_the_note_splits_code_and_tests(self):
        note = DP.note(self.repo, "src/billing/invoice.rs")
        self.assertIn(
            "imported by 2 file(s): `src/api.rs`, `src/billing/refunds.rs`", note
        )
        self.assertIn("tested by `tests/billing.rs`", note)

    def test_a_re_export_in_the_parent_module_counts(self):
        write(
            self.repo,
            "src/billing/mod.rs",
            "pub mod invoice;\npub mod refunds;\npub(crate) use self::invoice::{total as invoice_total};\n",
        )
        write(self.repo, "src/ledger.rs", "use crate::billing::invoice_total;\n")
        write(
            self.repo, "src/audit.rs", "fn f() { crate::billing::invoice_total(); }\n"
        )
        write(self.repo, "src/other.rs", "use crate::billing::refunds;\n")
        found = DP.importers(self.repo, "src/billing/invoice.rs")[0]
        self.assertIn("src/ledger.rs", found)
        self.assertIn("src/audit.rs", found)
        self.assertIn("src/billing/mod.rs", found)
        self.assertNotIn("src/other.rs", found)


class Layout(StandardRules):
    def test_rust_service(self):
        write(self.repo, "Cargo.toml", CARGO)
        self.init("service", "src")
        write(
            self.repo,
            "src/main.rs",
            'mod core;\nfn main() { let k = std::env::var("K"); }\n',
        )
        write(
            self.repo, "build.rs", 'fn main() { std::env::var("OUT_DIR").unwrap(); }\n'
        )
        write(
            self.repo,
            "src/core/orders.rs",
            "use crate::connectors::database::save;\n"
            "use crate::config::Settings;\n"
            'fn f() { let _ = std::env::var("X"); reqwest::get("u"); }\n',
        )
        write(
            self.repo,
            "src/connectors/database/pg.rs",
            "use sqlx::PgPool;\nuse crate::core::orders;\n",
        )
        write(
            self.repo,
            "src/entrypoints/http.rs",
            "use tonic::transport::Server;\nuse crate::core::orders;\n",
        )
        write(
            self.repo,
            "src/config/mod.rs",
            "pub fn load() { dotenvy::dotenv().ok(); }\n",
        )
        write(self.repo, "tests/orders.rs", "use shop_api::connectors::database;\n")
        self.assertEqual(
            sorted(self.messages("GW102")),
            [
                (
                    "src/core/orders.rs line 1: core/ imports connectors/ (crate::connectors::database::save), "
                    "which the service profile forbids"
                ),
                (
                    "src/core/orders.rs line 2: core/ imports config/ (crate::config::Settings), which the service "
                    "profile forbids"
                ),
            ],
        )  # connectors may import core; entrypoints may use tonic; a test may import anything
        self.assertEqual(
            self.messages("GW103"),
            [
                "src/core/orders.rs line 3: core/ uses reqwest, which talks to an outside system"
            ],
        )
        self.assertEqual(
            self.messages("GW105"),
            ["src/core/orders.rs line 3: core/ reads environment variables"],
        )  # main.rs and build.rs are wiring; config/ may read settings
        self.assertEqual(self.messages("GW104"), [])

    def test_profile_guess(self):
        write(self.repo, "Cargo.toml", CARGO)
        self.assertEqual(L.guess_profile(self.repo), "service")
        write(
            self.repo,
            "Cargo.toml",
            '[package]\nname = "t"\n[dependencies]\nclap = { version = "4" }\n',
        )
        self.assertEqual(L.guess_profile(self.repo), "cli")
        write(
            self.repo,
            "Cargo.toml",
            '[package]\nname = "t"\n[dependencies]\nserde = "1"\n',
        )
        self.assertEqual(L.guess_profile(self.repo), "library")


class CodeMapAndQuality(Base):
    def setUp(self):
        super().setUp()
        self.repo = self.root / "repo"
        git_init(self.repo)
        write(self.repo, "Cargo.toml", CARGO)
        write(self.repo, "src/main.rs", "fn main() {}\n")
        write(self.repo, "src/lib.rs", "pub mod store;\n")
        write(
            self.repo,
            "src/store/pg.rs",
            'use sqlx::PgPool;\npub fn url() -> String { std::env::var("DATABASE_URL").unwrap() }\n',
        )

    def test_the_map_names_rust_and_its_outside_systems(self):
        f = M.facts(self.repo)
        self.assertEqual(f["languages"], {"Rust": 3})
        self.assertIn(
            {"kind": "database", "library": "sqlx", "files": ["src/store/pg.rs"]},
            f["systems"],
        )
        self.assertIn("src/store/pg.rs", f["settings"])
        self.assertIn("src/lib.rs", f["wiring"])

    def test_quality_counts_rust_as_rust(self):
        self.assertEqual(Q.languages(self.repo).get("rust"), 3)
        self.assertNotIn("javascript", Q.languages(self.repo))

    def test_secrets_read_rust_env_names(self):
        import groundwork_secrets as S

        names = S.read_names(self.repo, L.whole_repo(self.repo))
        self.assertEqual(names["DATABASE_URL"][0], "src/store/pg.rs")

    def test_check_runs_on_a_rust_repo(self):
        ca(self.repo, "init")
        r = ca(self.repo, "codemap")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("sqlx", (self.repo / "CODEMAP.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
