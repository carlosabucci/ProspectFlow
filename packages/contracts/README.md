# HTTP contracts

`openapi.yaml` is an OpenAPI 3.1 definition in JSON syntax, which is also valid YAML. The generator checks its path, explicit method and operation ID pairs against the offline Flask route snapshot. Flask adds HEAD and OPTIONS itself; the Python snapshot also checks those. The endpoints already consumed by the React packages have concrete payload schemas; other legacy operation bodies remain open objects until characterized.
