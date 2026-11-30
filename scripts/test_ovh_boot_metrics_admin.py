#!/usr/bin/env python3
"""Synthetic parser fixtures for the operator-only migration, no privileged work."""
import importlib.util
from pathlib import Path
p=Path(__file__).with_name("ovh_boot_metrics_admin.py")
spec=importlib.util.spec_from_file_location("boot_admin",p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
chat='''# This is a transient unit file
[Unit]
Description=Test
[Service]
WorkingDirectory=/srv/swrlz/staging/chat-ovh-preview
NoNewPrivileges=yes
User=nonroot
Group=nonroot
ExecStart=
ExecStart="/srv/swrlz/chat-venv/bin/python" "-m" "uvicorn" "ovh_chat:app" "--host" "127.0.0.1" "--port" "8766"
'''
coder='''[Unit]
Description=Test
[Service]
ExecStart=/srv/swrlz/runtime/llama.cpp/build/bin/llama-server \\
 -m /model.gguf \\
 --host 127.0.0.1 --port 16947 -t 8 -tb 8 -c 8192 -ngl 0
[Install]
WantedBy=multi-user.target
'''
c=m.candidate_chat(chat)
assert m.exec_start(c)==m.exec_start(chat)
assert "Restart=on-failure" in c and "WantedBy=multi-user.target" in c and "ExecStartPre=" in c
d=m.candidate_metrics(coder)
assert m.exec_start(coder+"\n"+d)==m.exec_start(coder)+" --metrics"
for invalid in (coder.replace("127.0.0.1","0.0.0.0"),coder.replace("-t 8","--metrics -t 8")):
    try:m.candidate_metrics(invalid)
    except RuntimeError:pass
    else:raise AssertionError("unsafe or duplicate config accepted")
assert m.source_kind("yes",str(m.TRANSIENT))==m.TRANSIENT
assert m.source_kind("no",str(m.RUNTIME_FALLBACK))==m.RUNTIME_FALLBACK
for state,fragment in (("no",str(m.CHAT_FILE)),("yes",str(m.RUNTIME_FALLBACK)),("no","/tmp/untrusted.service")):
    try:m.source_kind(state,fragment)
    except RuntimeError:pass
    else:raise AssertionError("Unexpected source accepted")
print("SWRLZ_BOOT_ADMIN_FIXTURES_OK")
