#!/bin/sh
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
set -eu
exec python3 "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/acceptance.py" "$@"
