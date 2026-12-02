"""Options of the highlights video (`--extract_mode long`): one schema, one flag (`--highlights KEY=VALUE`), see engine/mode_options.py."""
from engine.mode_options import Option, OptionSet

OPTIONS = [
    Option("cold_open", "switch", True, "start the highlights video with a short teaser of its strongest line (not with --tighten; `cold_open=off` turns it off)"),
]
HIGHLIGHTS = OptionSet("highlights", OPTIONS)
