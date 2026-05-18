"""Run this script once to generate code_reference.txt with all project code."""
import os

FILES = [
    ("requirements.txt",                 "requirements.txt"),
    ("database.py",                      "database.py"),
    ("app.py",                           "app.py"),
    ("static/css/style.css",             "static/css/style.css"),
    ("templates/base.html",             "templates/base.html"),
    ("templates/dashboard.html",        "templates/dashboard.html"),
    ("templates/properties.html",       "templates/properties.html"),
    ("templates/tenants.html",          "templates/tenants.html"),
    ("templates/maintenance.html",      "templates/maintenance.html"),
    ("templates/payments.html",         "templates/payments.html"),
]

out = ["=" * 70, "  PROPERTY MANAGEMENT SYSTEM — FULL CODE REFERENCE", "=" * 70, ""]

for label, path in FILES:
    out.append(f"\n{'=' * 70}")
    out.append(f"  FILE: {label}")
    out.append(f"{'=' * 70}\n")
    try:
        with open(path, encoding="utf-8") as f:
            out.append(f.read())
    except FileNotFoundError:
        out.append(f"[FILE NOT FOUND: {path}]")

result = "\n".join(out)
with open("code_reference.txt", "w", encoding="utf-8") as f:
    f.write(result)

print(f"Done! code_reference.txt created ({len(result):,} characters, {len(result.splitlines())} lines)")
