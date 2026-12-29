#!/bin/bash
set -eu
cd "$(dirname "$0")"
swiftc -O -suppress-warnings Analysis.swift Link.swift main.swift -o director
