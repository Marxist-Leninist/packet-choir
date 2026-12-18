# Packet Choir

Turn a device's status into a three-part tune. The same notes that say “all good” also tell you when an HTTP check slows down or stops responding correctly.

- Healthy: the voice sings its usual note.
- Slow (250 ms or longer): the note falls a perfect fifth.
- Unavailable: the voice drops out.
- Recovered: the missing note returns to the chord.

Click **Enable sound**, then **Rehearse a failure**. The rehearsal injects a real 360 ms software delay into the Melody route and returns an HTTP 503 from Bass for 15 seconds. All three HTTP checks run against an internal loopback server with no remote targets. There is no microphone, authentication, dependency on an LLM, or collection of personal data. Sound is always opt-in.

[Watch the 66-second Linux preview](https://github.com/Marxist-Leninist/packet-choir/releases/tag/v0.1.0-preview).

## Local run and tests

```sh
python3 choir.py
# Open http://127.0.0.1:8080/
python3 -m unittest -v tests.py
```

The Browser smoke test and evidence capture use Python Playwright and a Chromium installation at `/usr/bin/chromium`; run `python3 capture.py` in an isolated test environment.

## Container run

```sh
docker build -t packet-choir:v0.1.0 .
docker run --rm -p 127.0.0.1:8080:8080 packet-choir:v0.1.0
```

## Admiral x86 deployment

Use a device or blank disposable test disk that can run Admiral OS. Do not flash a disk you rely on.

1. Publish the image built by the Dockerfile to a container registry you control. Substitute the public versioned image reference in `docker-compose.yml`.
2. Run `admrl build --check` followed by `admrl build` using the [official build guide](https://docs.admrl.co/getting-started/build-from-compose/). These files target x86 and disable optional telemetry. No account token belongs in this repository.
3. Boot or install only onto a disposable disk. Allow port 8080 only on your test network. Load the dashboard, run the 15-second rehearsal, and check the three status transitions.
4. If entering the contest, also obtain a free Admiral account and follow the [official rules](https://admrl.co/holiday-pi-bake-off#rules).

At this preview stage the HTTP and browser checks have been tested on Linux. This is not a claim of an Admiral deployment. The included fixtures do not measure external appliances. They allow the demo to be reproduced without network access or credentials.

Built with AI assistance. No proprietary code, private device details or production logs are included.
