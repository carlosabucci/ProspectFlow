#!/usr/bin/env python3
"""Compatibility entrypoint for source checkouts and existing WSGI imports."""

import sys

if __name__ == "__main__":
    from prospectflow.cli import main

    main()
else:
    from prospectflow import app as application_module

    sys.modules[__name__] = application_module
