import sys

from app.domains.timesheets import service as _impl

sys.modules[__name__] = _impl
