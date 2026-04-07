from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml


# Default severities for each rule as specified in Section 3
RULE_DEFAULT_SEVERITIES: dict[str, str] = {
    "MD001": "error",
    "MD002": "error",
    "MD003": "error",
    "MD004": "error",
    "MD005": "error",
    "MD006": "error",
    "MD007": "warning",
    "MD008": "error",
    "MD009": "warning",
    "MD010": "warning",
    "MD011": "warning",
    "MD012": "warning",
    "MD013": "warning",
    "MD014": "warning",
    "MD015": "error",
    "MD016": "error",
}


@dataclass
class RuleConfig:
    enabled: bool = True
    severity: str = "error"


@dataclass
class Config:
    rules: dict[str, RuleConfig] | None = None
    heading_style: str = "consistent"
    ul_style: str = "consistent"
    ol_style: str = "consistent"
    code_fence_style: str = "consistent"
    line_length: int = 80

    def __post_init__(self) -> None:
        if self.rules is None:
            self.rules = {
                rule_id: RuleConfig(enabled=True, severity=sev)
                for rule_id, sev in RULE_DEFAULT_SEVERITIES.items()
            }

    def is_rule_enabled(self, rule_id: str) -> bool:
        if self.rules is None:
            return False
        rc = self.rules.get(rule_id)
        if rc is None:
            return False
        return rc.enabled

    def severity_of(self, rule_id: str) -> str:
        if self.rules is None:
            raise KeyError(rule_id)
        return self.rules[rule_id].severity

    @classmethod
    def load(cls, explicit_path: str | None = None) -> "Config":
        config_path: Path | None = None

        if explicit_path is not None:
            config_path = Path(explicit_path)
            if not config_path.exists():
                raise FileNotFoundError(f"Configuration file not found: {explicit_path}")
        else:
            cwd_config = Path.cwd() / ".mdlint.yaml"
            if cwd_config.exists():
                config_path = cwd_config
            else:
                home_config = Path.home() / ".config" / "mdlint" / ".mdlint.yaml"
                if home_config.exists():
                    config_path = home_config

        if config_path is None:
            return cls()

        with open(config_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        if data is None:
            return cls()

        return cls._from_dict(data)

    @classmethod
    def _from_dict(cls, data: dict) -> "Config":
        config = cls()

        known_keys = {"rules", "heading_style", "ul_style", "ol_style", "code_fence_style", "line_length"}

        if "heading_style" in data:
            config.heading_style = data["heading_style"]
        if "ul_style" in data:
            config.ul_style = data["ul_style"]
        if "ol_style" in data:
            config.ol_style = data["ol_style"]
        if "code_fence_style" in data:
            config.code_fence_style = data["code_fence_style"]
        if "line_length" in data:
            config.line_length = data["line_length"]

        if "rules" in data and isinstance(data["rules"], dict):
            for rule_id, rule_data in data["rules"].items():
                if rule_id not in RULE_DEFAULT_SEVERITIES:
                    continue  # silently ignore unknown rule IDs
                if rule_data is None:
                    rule_data = {}
                if rule_id in config.rules:
                    if "enabled" in rule_data:
                        config.rules[rule_id].enabled = rule_data["enabled"]
                    if "severity" in rule_data:
                        config.rules[rule_id].severity = rule_data["severity"]

        return config
