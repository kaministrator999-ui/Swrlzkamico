"""Pure rendering for a trusted, separately provisioned owner broker."""
import re
from tuning_store import validate
from tuning_runtime import coder_arguments

def render_coder_dropin(original, settings):
    settings = validate("coder", settings)
    argv = coder_arguments(original, settings)
    if argv[0] != "/srv/swrlz/runtime/llama.cpp/build/bin/llama-server":
        raise ValueError("Unexpected Coder executable")
    # Fail closed on systemd expansion, shell-like syntax and ambiguous quoting.
    if any(not re.fullmatch(r"[A-Za-z0-9_./:=,+@-]+", arg) for arg in argv):
        raise ValueError("Unsupported systemd argument")
    lines = ["[Service]", "ExecStart=", "ExecStart=" + " ".join(argv)]
    if "ram_mib" in settings:
        lines.append("MemoryMax=" + str(settings["ram_mib"] * 1048576))
    if "swap_mib" in settings:
        lines.append("MemorySwapMax=" + str(settings["swap_mib"] * 1048576))
    return "\n".join(lines) + "\n"
