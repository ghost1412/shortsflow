"""Options of the highlights video (`--extract_mode long`): one schema, one flag (`--highlights KEY=VALUE`), see engine/mode_options.py."""
from engine.mode_options import Option, OptionSet

OPTIONS = [
    Option("cold_open", "switch", True, "start the highlights video with a short teaser of its strongest line (not with --tighten; `cold_open=off` turns it off)"),
    Option("full", "switch", False, "game recordings: keep all the play, so every mission is complete; only pause menus, loading and black screens are cut (frames go to Gemini when its key is set, else a local Ollama model looks)"),
]
HIGHLIGHTS = OptionSet("highlights", OPTIONS)
