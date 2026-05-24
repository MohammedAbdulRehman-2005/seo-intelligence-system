import sys
import logging
logging.basicConfig(level=logging.DEBUG)
try:
    from prophet.models import CmdStanPyBackend
    CmdStanPyBackend()
except Exception as e:
    import traceback
    with open("prophet_err.txt", "w") as f:
        traceback.print_exc(file=f)
