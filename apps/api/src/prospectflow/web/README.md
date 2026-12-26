# Web adapters

HTTP response adapters live here. The existing `server.py` keeps route registration, endpoint names and the runtime configuration. Pass paths and other dependencies to these modules. Avoid starting workers or reaching providers from local-data adapters.
