# Copyright (c) 2026, Danish Khan and contributors
# For license information, please see license.txt

"""Board vocabulary, in one place.

`TR Item.state` is a Select, so its options live in the DocType JSON as well as
here. The two must agree, and `test_constants.py` asserts that they do — a
mismatch would mean a column the board renders but no item can ever hold.
"""

#: Left-to-right column order on the board. Also the Select's option order.
STATE_SEQUENCE = [
	"Backlog",
	"Todo",
	"In Progress",
	"Done",
	"Cancelled",
]

#: Column dot colours. Served to the board so the palette is decided once,
#: server-side, rather than duplicated in the frontend.
STATE_COLORS = {
	"Backlog": "#94a3b8",
	"Todo": "#64748b",
	"In Progress": "#f59e0b",
	"Done": "#10b981",
	"Cancelled": "#ef4444",
}

#: Where a new item lands when the caller names no state.
DEFAULT_STATE = "Todo"

#: Reaching one of these stamps `completed_at`; leaving clears it.
TERMINAL_STATES = ("Done", "Cancelled")

#: Options string as the DocType JSON stores it.
STATE_OPTIONS = "\n".join(STATE_SEQUENCE)
