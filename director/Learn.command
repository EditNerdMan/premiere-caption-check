#!/bin/bash
set -eu
cd "$(dirname "$0")"
.venv/bin/python wizard.py
