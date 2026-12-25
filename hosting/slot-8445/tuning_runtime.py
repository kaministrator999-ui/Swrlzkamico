"""Pure argument transformations; never execute commands or restart services."""
from tuning_store import validate

FLAGS = {"threads": "--threads", "threads_batch": "--threads-batch",
         "context": "--ctx-size", "batch": "--batch-size",
         "ubatch": "--ubatch-size", "parallel": "--parallel"}
ALIASES = {"-t": "--threads", "-tb": "--threads-batch", "-c": "--ctx-size",
           "-b": "--batch-size", "-ub": "--ubatch-size", "-np": "--parallel"}

def startup_arguments(model, original, settings):
    settings = validate(model, settings)
    if not isinstance(original, (list, tuple)) or not original or any(not isinstance(a,str) or "\x00" in a for a in original):
        raise ValueError("Invalid original arguments")
    if settings.get("mlock") and settings.get("swap_mib", 0):
        raise ValueError("Memory locking conflicts with swap experiment")
    if "batch" in settings and "ubatch" in settings and settings["ubatch"] > settings["batch"]:
        raise ValueError("Micro-batch exceeds batch")
    replaced = {FLAGS[k] for k in settings if k in FLAGS}
    toggles = set()
    if "mmap" in settings:
        toggles.update(("--mmap", "--no-mmap"))
    if "mlock" in settings:
        toggles.add("--mlock")
    out = [original[0]]
    i = 1
    while i < len(original):
        arg = original[i]
        flag, eq, _ = arg.partition("=")
        flag = ALIASES.get(flag, flag)
        if flag in replaced:
            if not eq and (i+1 >= len(original) or original[i+1].startswith("-")):
                raise ValueError("Malformed original argument")
            i += 1 if eq else 2
        elif flag in toggles:
            i += 1
        else:
            out.append(arg)
            i += 1
    for key, flag in FLAGS.items():
        if key in settings:
            out.extend((flag, str(settings[key])))
    if "mmap" in settings:
        out.append("--mmap" if settings["mmap"] else "--no-mmap")
    if settings.get("mlock"):
        out.append("--mlock")
    return out

def coder_arguments(original, settings):
    return startup_arguments("coder", original, settings)

def vision_arguments(original, settings):
    return startup_arguments("vision", original, settings)
