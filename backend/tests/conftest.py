import faulthandler
import os

# Guard tests against silent hangs and avoid startup queue dispatch during local runs.
os.environ.setdefault("APP_ENV", "test")
faulthandler.enable()
