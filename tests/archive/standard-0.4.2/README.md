# Archived Standard 0.4.2 tests

These four source files are preserved unchanged from the Standard 0.4.2 engine:
`dynamics.cpp`, `gain_clock_observed.cpp`, `measured_reference_dynamics.cpp`,
and `routing_observed.cpp`.

They assert the delayed Standard engine's FFT reconstruction, 1,343/2,687-sample
latency, native-block control staging, and limiter/Mix route. Those observations
are not Live acceptance criteria. Running these tests against zero-latency Live
would assert the wrong engine model.

The default CTest suite uses `tests/live_dynamics.cpp` and
`tests/live_controls_observed.cpp` instead. The latter contains sparse scalar
observations only: no vendor audio, recovered impulse arrays, or reference data
files are required. Passing these tests does not establish sonic identity.

To run the historical tests, explicitly configure
`FOCUS_STANDARD_TEST_INCLUDE_DIR` to a frozen Standard include directory which
contains `focus/dynamics.hpp` and its dependencies. CMake compiles these archive
targets against that directory separately, without linking the Live interface:

```sh
cmake -S . -B build-standard-history \
  -DFOCUS_STANDARD_TEST_INCLUDE_DIR=/absolute/frozen-standard/include
cmake --build build-standard-history
ctest --test-dir build-standard-history -R '^focus_standard_' --output-on-failure
```

No historical targets are registered unless that path is explicitly supplied.
