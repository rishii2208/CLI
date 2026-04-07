"""Tests for mdlint.config module (RuleConfig and Config)."""
import pytest
import os
import tempfile

try:
    from mdlint.config import Config, RuleConfig
except ImportError:
    Config = None
    RuleConfig = None

# Default severities per Section 3 of prompt.md
DEFAULT_SEVERITIES = {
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

ALL_RULE_IDS = [f"MD{i:03d}" for i in range(1, 17)]


class TestRuleConfig:

    def test_importable(self):
        assert RuleConfig is not None, "RuleConfig should be importable from mdlint.config"

    def test_defaults(self):
        assert RuleConfig is not None, "RuleConfig not importable"
        rc = RuleConfig()
        assert rc.enabled is True
        assert rc.severity == "error"

    def test_custom_values(self):
        assert RuleConfig is not None, "RuleConfig not importable"
        rc = RuleConfig(enabled=False, severity="warning")
        assert rc.enabled is False
        assert rc.severity == "warning"


class TestConfig:

    def test_importable(self):
        assert Config is not None, "Config should be importable from mdlint.config"

    def test_default_has_all_sixteen_rules(self):
        assert Config is not None, "Config not importable"
        c = Config()
        assert c.rules is not None
        for rid in ALL_RULE_IDS:
            assert rid in c.rules, f"{rid} missing from default config"

    def test_exactly_sixteen_rules(self):
        assert Config is not None, "Config not importable"
        c = Config()
        assert len(c.rules) == 16

    def test_default_severities_match(self):
        assert Config is not None, "Config not importable"
        c = Config()
        for rid, sev in DEFAULT_SEVERITIES.items():
            assert c.rules[rid].severity == sev, (
                f"{rid} should have default severity '{sev}'"
            )

    def test_all_rules_enabled_by_default(self):
        assert Config is not None, "Config not importable"
        c = Config()
        for rid in ALL_RULE_IDS:
            assert c.rules[rid].enabled is True, f"{rid} should be enabled by default"

    def test_default_style_fields(self):
        assert Config is not None, "Config not importable"
        c = Config()
        assert c.heading_style == "consistent"
        assert c.ul_style == "consistent"
        assert c.ol_style == "consistent"
        assert c.code_fence_style == "consistent"
        assert c.line_length == 80

    def test_is_rule_enabled_known(self):
        assert Config is not None, "Config not importable"
        c = Config()
        assert c.is_rule_enabled("MD001") is True

    def test_is_rule_enabled_disabled(self):
        assert Config is not None, "Config not importable"
        c = Config()
        c.rules["MD001"].enabled = False
        assert c.is_rule_enabled("MD001") is False

    def test_is_rule_enabled_unknown(self):
        assert Config is not None, "Config not importable"
        c = Config()
        assert c.is_rule_enabled("MD999") is False

    def test_severity_of_known(self):
        assert Config is not None, "Config not importable"
        c = Config()
        assert c.severity_of("MD001") == "error"
        assert c.severity_of("MD007") == "warning"

    def test_severity_of_unknown_raises_keyerror(self):
        assert Config is not None, "Config not importable"
        c = Config()
        with pytest.raises(KeyError):
            c.severity_of("MD999")

    def test_load_default_when_no_file(self):
        assert Config is not None, "Config not importable"
        with tempfile.TemporaryDirectory() as d:
            orig = os.getcwd()
            try:
                os.chdir(d)
                c = Config.load()
                assert c.line_length == 80
                assert c.heading_style == "consistent"
            finally:
                os.chdir(orig)

    def test_load_explicit_missing_raises(self):
        assert Config is not None, "Config not importable"
        with pytest.raises(FileNotFoundError):
            Config.load(explicit_path="/nonexistent/path/.mdlint.yaml")

    def test_load_explicit_yaml_values(self):
        assert Config is not None, "Config not importable"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write("line_length: 120\nheading_style: atx\n")
            f.flush()
            path = f.name
        try:
            c = Config.load(explicit_path=path)
            assert c.line_length == 120
            assert c.heading_style == "atx"
        finally:
            os.unlink(path)

    def test_load_ignores_unknown_top_level_keys(self):
        assert Config is not None, "Config not importable"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write("line_length: 100\nfoobarbaz: 42\n")
            f.flush()
            path = f.name
        try:
            c = Config.load(explicit_path=path)
            assert c.line_length == 100
        finally:
            os.unlink(path)

    def test_load_cwd_mdlint_yaml(self):
        assert Config is not None, "Config not importable"
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, ".mdlint.yaml"), "w") as f:
                f.write("line_length: 90\n")
            orig = os.getcwd()
            try:
                os.chdir(d)
                c = Config.load()
                assert c.line_length == 90
            finally:
                os.chdir(orig)

    def test_load_rules_from_yaml(self):
        assert Config is not None, "Config not importable"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write("rules:\n  MD007:\n    enabled: false\n")
            f.flush()
            path = f.name
        try:
            c = Config.load(explicit_path=path)
            assert c.rules["MD007"].enabled is False
            # Rules not mentioned in YAML retain defaults
            assert c.rules["MD001"].enabled is True
        finally:
            os.unlink(path)

    def test_load_ignores_unknown_rule_ids(self):
        assert Config is not None, "Config not importable"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write("rules:\n  MDXXX:\n    enabled: false\n")
            f.flush()
            path = f.name
        try:
            c = Config.load(explicit_path=path)
            assert "MDXXX" not in c.rules
        finally:
            os.unlink(path)

    def test_load_home_config_fallback(self):
        """Config.load fallback to ~/.config/mdlint/.mdlint.yaml when no cwd file."""
        assert Config is not None, "Config not importable"
        config_dir = os.path.join(os.path.expanduser("~"), ".config", "mdlint")
        config_file = os.path.join(config_dir, ".mdlint.yaml")
        had_file = os.path.exists(config_file)
        had_dir = os.path.isdir(config_dir)
        try:
            os.makedirs(config_dir, exist_ok=True)
            # If a file already existed, back it up
            backup = None
            if had_file:
                backup = config_file + ".bak"
                os.rename(config_file, backup)
            with open(config_file, "w") as f:
                f.write("line_length: 42\n")
            with tempfile.TemporaryDirectory() as d:
                orig = os.getcwd()
                try:
                    os.chdir(d)
                    c = Config.load()
                    assert c.line_length == 42
                finally:
                    os.chdir(orig)
        finally:
            if os.path.exists(config_file):
                os.unlink(config_file)
            if backup:
                os.rename(backup, config_file)
            elif not had_dir:
                try:
                    os.rmdir(config_dir)
                except OSError:
                    pass

    def test_load_rules_severity_from_yaml(self):
        assert Config is not None, "Config not importable"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write("rules:\n  MD001:\n    severity: warning\n")
            f.flush()
            path = f.name
        try:
            c = Config.load(explicit_path=path)
            assert c.rules["MD001"].severity == "warning"
        finally:
            os.unlink(path)

    def test_load_invalid_yaml_raises(self):
        """Config.load with malformed YAML raises yaml.YAMLError."""
        assert Config is not None, "Config not importable"
        import yaml
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            f.write("invalid: [unterminated\n")
            f.flush()
            path = f.name
        try:
            with pytest.raises(yaml.YAMLError):
                Config.load(explicit_path=path)
        finally:
            os.unlink(path)
