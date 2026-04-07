from dataclasses import dataclass


@dataclass(frozen=True)
class Violation:
    file_path: str
    line: int
    column: int
    rule_id: str
    severity: str
    message: str

    def format(self) -> str:
        return f"{self.file_path}:{self.line}:{self.column}: {self.severity} {self.rule_id} {self.message}"
