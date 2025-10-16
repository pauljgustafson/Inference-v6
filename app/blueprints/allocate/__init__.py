from flask import Blueprint
bp = Blueprint("allocate", __name__, template_folder="templates")
# Ensure routes are imported so endpoints register
from . import routes  # noqa: E402,F401
