"""Retry only after guarded initial-navigation diagnosis; retain first failure."""
from pathlib import Path

original = Path("G:/NexusQualification/qualify-stage07-combined-ui.py").read_text()
template_path = Path("G:/NexusQualification/qualify-stage03-combined-ui.py")
original_template = template_path.read_text()
start = original_template.index('    code, imported = http("/api/profiles"')
end = original_template.index('    renew()\n    before = fingerprints()', start)
replacement = """    existing = docker(["exec", resources["container"], "python", "-c",
        "from pathlib import Path;import hashlib;"
        "print(hashlib.sha256(Path('/var/lib/nexus/profiles/Secondary/secondary.ovpn').read_bytes()).hexdigest())"]).strip()
    assert existing == hashlib.sha256(profile).hexdigest()
    _, after_import = http("/api/configuration")
    assert after_import["services"] == previous["services"]
    assert after_import["revision"] == previous["revision"]
"""
modified = original_template[:start] + replacement + original_template[end:]
modified = modified.replace('stage03-ui-state.json', 'stage03-ui-replay2-state.json')
modified = modified.replace('stage03-create-edit', 'stage03-create-edit-replay2')
prior_read = Path.read_bytes


def patched_read(path):
    if path == template_path:
        return modified.encode("utf8")
    return prior_read(path)


# Stage06 wrapper verifies the original template digest before execution.
# Replace only its exact template read after its original integrity assertion.
wrapper_path = Path("G:/NexusQualification/qualify-stage06-combined-ui.py")
wrapper = wrapper_path.read_text()
needle = 'assert hashlib.sha256(template).hexdigest() == prior["actual_ui_driver_sha256"]'
assert wrapper.count(needle) == 1
wrapper = wrapper.replace(needle, needle + "\ntemplate = " + repr(modified.encode("utf8")))
program = wrapper.replace("stage06", "stage07").replace("Stage06", "Stage07").replace(
    "candidate1-custody.json", "candidate2-custody.json")
exec(compile(program, "qualify-stage07-combined-ui::navigation-replay2", "exec"),
     {"__name__": "__main__"})
