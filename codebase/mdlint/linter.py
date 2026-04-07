from mdlint.config import Config
from mdlint.violation import Violation
from mdlint.rules.builtin import RULES


class Linter:
    def __init__(self, config: Config) -> None:
        self.config = config

    def lint_text(self, text: str, file_path: str) -> list[Violation]:
        # Strip UTF-8 BOM
        if text.startswith("\ufeff"):
            text = text[1:]

        if not text:
            return []

        lines = text.splitlines()

        all_violations: list[Violation] = []
        for rule_id in sorted(RULES.keys()):
            if self.config.is_rule_enabled(rule_id):
                rule_fn = RULES[rule_id]
                violations = rule_fn(lines, self.config, file_path)
                all_violations.extend(violations)

        all_violations.sort(key=lambda v: (v.line, v.column, v.rule_id))
        return all_violations

    def lint_file(self, path: str) -> list[Violation]:
        with open(path, "r", encoding="utf-8-sig") as f:
            text = f.read()
        # Strip BOM if present (utf-8-sig handles it, but also handle manually)
        if text.startswith("\ufeff"):
            text = text[1:]
        return self.lint_text(text, path)
