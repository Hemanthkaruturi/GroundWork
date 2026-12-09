"""Who depends on an edited file (STANDARD.md §5g): the after-edit hook names the files that import it."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import groundwork_deps as DP
from test_flow import Base, git_init, hook


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


class Importers(Base):
    def setUp(self):
        super().setUp()
        self.repo = self.root / "repo"
        git_init(self.repo)

    def found(self, rel):
        return DP.importers(self.repo, rel)[0]

    def test_python_absolute_relative_and_package_imports(self):
        write(self.repo, "shop/__init__.py", "")
        write(self.repo, "shop/billing/__init__.py", "from .invoice import total\n")
        write(self.repo, "shop/billing/invoice.py", "def total(): ...\n")
        write(self.repo, "shop/api.py", "from shop.billing.invoice import total\n")
        write(self.repo, "shop/cli.py", "from shop.billing import invoice\n")
        write(self.repo, "shop/jobs.py", "import shop.billing.invoice as inv\n")
        write(self.repo, "shop/other.py", "from shop.billing import refunds\n")
        write(
            self.repo,
            "tests/test_invoice.py",
            "from shop.billing.invoice import total\n",
        )
        self.assertEqual(
            self.found("shop/billing/invoice.py"),
            [
                "shop/api.py",
                "shop/billing/__init__.py",
                "shop/cli.py",
                "shop/jobs.py",
                "tests/test_invoice.py",
            ],
        )
        self.assertEqual(
            self.found("shop/billing/__init__.py"), ["shop/cli.py", "shop/other.py"]
        )

    def test_python_src_layout_and_sibling_scripts(self):
        write(self.repo, "src/app/__init__.py", "")
        write(self.repo, "src/app/core.py", "x = 1\n")
        write(self.repo, "src/app/main.py", "from app.core import x\n")
        write(self.repo, "scripts/helpers.py", "y = 1\n")
        write(self.repo, "scripts/run.py", "import helpers\n")
        self.assertEqual(self.found("src/app/core.py"), ["src/app/main.py"])
        self.assertEqual(self.found("scripts/helpers.py"), ["scripts/run.py"])

    def test_a_comment_or_a_similar_name_is_not_an_import(self):
        write(self.repo, "lib/orders.py", "x = 1\n")
        write(self.repo, "lib/a.py", "# from lib.orders import x\n")
        write(self.repo, "lib/b.py", "from lib.orders_old import x\n")
        self.assertEqual(self.found("lib/orders.py"), [])

    def test_javascript_relative_index_and_extension_imports(self):
        write(self.repo, "src/cart/total.ts", "export const t = 1\n")
        write(self.repo, "src/cart/index.ts", "export * from './total'\n")
        write(self.repo, "src/page.tsx", "import { t } from './cart/total.js'\n")
        write(self.repo, "src/api.ts", "const c = require('@/cart')\n")
        write(self.repo, "src/other.ts", "import x from 'total'\n")
        self.assertEqual(
            self.found("src/cart/total.ts"), ["src/cart/index.ts", "src/page.tsx"]
        )
        self.assertEqual(self.found("src/cart/index.ts"), ["src/api.ts"])

    def test_go_packages(self):
        write(self.repo, "go.mod", "module example.com/shop\n\ngo 1.22\n")
        write(self.repo, "billing/invoice.go", "package billing\n")
        write(self.repo, "billing/refund.go", "package billing\n")
        write(
            self.repo,
            "cmd/main.go",
            'package main\n\nimport (\n\t"fmt"\n\t"example.com/shop/billing"\n)\n',
        )
        self.assertEqual(self.found("billing/invoice.go"), ["cmd/main.go"])

    def test_the_hook_names_importers_and_tests(self):
        write(self.repo, "lib/__init__.py", "")
        write(self.repo, "lib/prices.py", "def price(): ...\n")
        write(self.repo, "lib/cart.py", "from lib.prices import price\n")
        write(self.repo, "tests/test_prices.py", "from lib.prices import price\n")
        o = hook(
            self.repo, "after-edit", {"file_path": str(self.repo / "lib/prices.py")}
        )
        ctx = o["additionalContext"]
        self.assertEqual(o["hookEventName"], "PostToolUse")
        self.assertIn("`lib/prices.py` is imported by 1 file(s): `lib/cart.py`", ctx)
        self.assertIn("tested by `tests/test_prices.py`", ctx)

    def test_nothing_to_say_says_nothing(self):
        write(self.repo, "lib/alone.py", "x = 1\n")
        self.assertIsNone(
            hook(
                self.repo, "after-edit", {"file_path": str(self.repo / "lib/alone.py")}
            )
        )
        self.assertIsNone(
            hook(self.repo, "after-edit", {"file_path": str(self.repo / "README.md")})
        )
        self.assertIsNone(hook(self.repo, "after-edit", {}))

    def test_a_patch_names_each_file(self):
        write(self.repo, "a.py", "x = 1\n")
        write(self.repo, "b.py", "import a\n")
        patch = "*** Begin Patch\n*** Update File: a.py\n@@\n-x = 1\n+x = 2\n*** End Patch\n"
        o = hook(self.repo, "after-edit", {"command": patch})
        self.assertIn("`a.py` is imported by 1 file(s): `b.py`", o["additionalContext"])

    def test_a_symlink_to_a_file_outside_the_repo_is_named_by_its_place_in_the_repo(
        self,
    ):
        outside = self.root / "shared" / "money.py"
        write(self.root, "shared/money.py", "x = 1\n")
        try:
            (self.repo / "money.py").symlink_to(outside)
        except OSError:
            self.skipTest("this system cannot make symlinks")
        write(self.repo, "shop.py", "import money\n")
        o = hook(self.repo, "after-edit", {"file_path": str(self.repo / "money.py")})
        self.assertIn(
            "`money.py` is imported by 1 file(s): `shop.py`", o["additionalContext"]
        )


if __name__ == "__main__":
    unittest.main()
