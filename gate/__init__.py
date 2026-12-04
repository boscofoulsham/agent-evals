"""Pre-send gate and monitors for AI outreach agents."""
import pathlib
import tomllib

RULES_PATH = pathlib.Path(__file__).resolve().parent.parent / "rules.toml"


def load_rules(path=None):
    with open(path or RULES_PATH, "rb") as f:
        return tomllib.load(f)
