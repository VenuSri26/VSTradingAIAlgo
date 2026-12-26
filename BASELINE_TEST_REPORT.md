# Offline baseline

At fb1ee8c on Windows, Python 3.11, mock mode and isolated SQLite, pytest ran 301 tests. 300 passed and test_complete_autonomous_paper_lifecycle_survives_state_reset failed at the expected entry. Starlette emitted a TestClient dependency deprecation warning. Pytest took 8.18 s and command wall time was 9.27 s. Windows reported 5.6 MiB for the launcher, which excludes the Python worker and cannot size a server. No throughput, live broker or Lightsail benchmark established.
