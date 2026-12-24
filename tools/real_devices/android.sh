#!/bin/sh
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# Host-side helper. Android itself does not need Python or root.
set -eu
exec python3 "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/acceptance.py" "$@"
