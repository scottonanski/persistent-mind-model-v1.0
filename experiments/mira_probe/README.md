# Mira speech-control probe

Run from the repository root using Node 20.6 or newer and an ignored local environment file containing `NUANCE_API_KEY`.

```sh
node --env-file=.env experiments/mira_probe/server.mjs
```

Open http://127.0.0.1:8731. Verify Mira in the Nuance developer Playground without starting a Playground call. Read usage and enter the organization's confirmed seconds-per-credit rate and its source. The public usage response reports credits and renewal time. The server checks that the included daily allowance covers the selected session cap before minting a token. Use headphones for the microphone and received-audio trial.

Start route A. Wait for the interface to show that recording has started and the floor is held. Ask three different spoken questions, including an ordinary question such as “What is two plus two?” Leave a gap between completed answers, and in route B include a closely timed follow-up to check transcript correlation. On a fourth exchange, speak over the reply and follow up. Use the floor release button only to test whether an already-issued route A response can play after release. If the final transcript never arrives while held, record that as route A's deciding observation.

Close the call and review the two-channel recording. Use the left channel to locate the end of each tester utterance and the right channel to locate first avatar speech, first substantive avatar speech, and any filler. Enter times relative to playback start. Overlap can yield negative latencies. Set absent onsets to blank and document the reason in the audible-answer field. For routes B and C, cross-check the transcript or tool arguments and IDs against the question actually heard.

A pass requires exactly one application-supplied answer per completed substantive turn, preservation of the blue envelope, seven, and brass keys, and appropriate interruption and follow-up behavior. Record the first decisive evidence. A measured control failure unlocks the next route. A pass or a blocker ends the experiment.

Evidence lives under the ignored `runs/<id>/` directory. The before and after snapshots show organization usage, which may include other consumers if the same key or organization is used elsewhere. The trace records inbound and outbound interface events, including corrections, and the review records audible evidence and both onset measures. SDK transport setup is outside the application event trace. This prototype requests microphone audio and disables camera capture.

Run the local transcript replay with `node --test experiments/mira_probe/turns.test.mjs`.
