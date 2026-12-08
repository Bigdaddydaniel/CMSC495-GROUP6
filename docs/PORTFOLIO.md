# Group 6 customer service platform

## Contribution record

| Team member | Position | Documented responsibilities |
| --- | --- | --- |
| Ethan Scampone | Lead Architect | Architecture diagrams, module boundaries, capacity assumptions, and architecture documentation |
| Tanvi Gupta | Interface Designer | API specifications, request/response schemas, validation, and interface documentation |
| Daniel Sandoval | Integration Lead | AI response workflow, conversation and feedback integration, failure recovery, and human handoff. Documented the Alpha self-review and corrected the CI test command. |

The team README and Unit 5 refinement report document these roles. [Commit history](https://github.com/Bigdaddydaniel/CMSC495-GROUP6/commits/main/) records repository changes. Design responsibilities do not establish individual commit authorship. No independent teammate sign-off was recorded in the repository at the baseline revision.

## Installation and demonstration

Use Python 3.11 (the hosted workflow version) and a terminal in the repository root. On macOS/Linux:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1`. Open http://127.0.0.1:8000/docs to use the interactive OpenAPI interface. Expand a route, choose **Try it out**, enter the request and select **Execute**. For a machine-readable contract open /openapi.json. Use synthetic identifiers and messages. Stop the server with Ctrl+C.

## User guide and API contract

| Method and path | Input | Successful result |
| --- | --- | --- |
| GET / | None | HTML landing page and team roster |
| GET /health | None | JSON with status and release |
| POST /chat | customer_id (1–50 characters), message (2–1000) | New conversation_id, status, answer, confidence, source, ticket_id |
| GET /conversations/{conversation_id} | ID from chat | Ordered customer and assistant messages |
| GET /tickets | None | List of tickets with customer ID, conversation ID, reason and status |
| POST /feedback | conversation_id, helpful (boolean), optional comment (up to 500 characters) | saved and the feedback record |

1. Submit `{"customer_id":"demo","message":"How do I reset my password?"}` to /chat. Expect answered, Account Support Policy, and a null ticket_id. The answer gives instructions.
2. Submit `{"customer_id":"demo","message":"I need a refund"}`. Expect escalated and a TKT-prefixed ticket ID. Copy its conversation_id.
3. Open /tickets and find the matching ticket. Retrieve /conversations/{conversation_id} using the copied ID. Compare the original request and reply.
4. Submit feedback with the copied ID, helpful set to true or false, and an optional comment. Expect saved to be true.
5. Try an unsupported topic such as a rattling laptop fan. The route should escalate with a null source. The confidence field is a similarity score on retrieval and a fixed 1.0 on an explicit policy handoff.

Every chat submission starts one exchange. Missing conversation IDs return 404 for history and feedback. Schema validation failures return 422. Records exist inside the current server process.

## Release and verification evidence

- Hosted Alpha CI [failed run](https://github.com/Bigdaddydaniel/CMSC495-GROUP6/actions/runs/44204204769) and [successful run](https://github.com/Bigdaddydaniel/CMSC495-GROUP6/actions/runs/44206706413). [Captured job record](evidence/hosted-ci.json) and [screenshot of the retrieved job evidence](evidence/hosted-ci.png).
- Local deployment: run `bash tools/demo_deploy.sh` from the repository root with curl installed and port 8716 free. The script starts Uvicorn on loopback, checks health plus both routing outcomes, and stops it. [Log](evidence/deployment.txt) and [screenshot](evidence/deployment.png). This verifies an ephemeral demo deployment. The archived hosted Alpha job ran tests only.
- Repeat measurements with `python tools/measure.py`. [Full results, dependencies, and coverage by module](evidence/measurements.json). The local run uses Python 3.12.16 and its available packages; the hosted workflow installs requirements.txt on Python 3.11.
- Eight test functions passed locally. The script uses Python tracing and counts distinct statement-start lines in app/*.py, excluding docstrings. 103/103 such lines executed. This metric does not measure branch coverage or correctness on unseen language.
- Benchmark uses in-process TestClient, 12 warmup calls before each run, then 300 evenly mixed chat calls. Expected HTTP and routing results matched for 600/600. One client achieved 417.5 requests/s (median 2.26 ms, p95 3.92 ms). Eight concurrent clients achieved 439.0 requests/s (median 15.82 ms, p95 26.59 ms). Single-machine measurements exclude external network and database latency.
- The packaged workflow runs pytest, collects metrics, deploys a temporary server on its runner, runs HTTP acceptance checks and uploads the logs. A hosted run of this extended workflow is required for GitHub-hosted deployment evidence.

## Source review and release decision

| Observation | Evidence | Consequence and action |
| --- | --- | --- |
| Ticket creation and history retrieval must agree on conversation identity. | app/main.py, app/tickets.py | tests/test_workflow.py now follows a refund into the queue and compares both saved messages. |
| The routing rule matches substrings. | app/ai.py | Negated and paraphrased requests need human-labeled evaluation before changing the threshold. |
| Conversation, ticket, and feedback stores are process-local. | app/conversations.py, app/tickets.py, app/feedback.py | Restarting clears records. Add transactional persistent storage and a restart acceptance test before a customer pilot. |
| Staff data currently has no authentication or ownership checks. | GET /tickets and GET /conversations/{conversation_id} in app/main.py | Limit the demonstration to synthetic data and loopback. Require role and record-level authorization before a pilot. |

Independent review remains outstanding. A teammate can use the existing peer review checklist to record findings against a specific commit in a pull request. The 10,000-concurrent-user architecture target remains unvalidated.
