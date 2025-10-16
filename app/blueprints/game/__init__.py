from flask import Blueprint
bp = Blueprint("game", __name__)
# Ensure routes are imported so endpoints register
from . import routes  # noqa: E402,F401
