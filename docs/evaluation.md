# Offline evaluation

Run Python 3.12 with the pinned direct requirements, then run `python verify.py` and `python evaluate.py`. Use a disposable checkout. No Gemini key is needed. The latter script creates two synthetic accounts in a temporary database. Tests use assertions, so keep Python optimization disabled.

| Check | Observed | What it measures |
| --- | --- | --- |
| Primary routing | 29/50 original, 50/50 revised | Same 50 hand-written prompts and expected categories, using the original ordered substring rules as the baseline |
| Mixed requests | 15/15 exact specialist sets | Explicit topics in compound prompts, including three topics in one request |
| Graph execution | 10/10 | Real LangGraph control flow with simulated model, memory and search dependencies |
| Local search | 30/30 expected passages in top five | Synthetic seminar locations with exact topic terms |
| Unsupported topics | 15/15 returned no match | Absent topics with the same question template |
| Planning | 15/15 | Five energy settings crossed with three progress levels |
| API | 82 HTTP status assertions plus content checks | Sign-in, protected endpoints, cross-account access, validation, document lookup, memory and logout |

## What changed

“Study my career options” previously matched study and dispatched study plus skill gap. The new rules select study and future. For 15 mixed requests, the original primary category covered 14 of 31 expected labels. Multiple matches now cover all 31. This compares routing coverage only. A single model may still answer a compound question well. More branches can raise cost and latency.

## Where this can fail

The regression set was designed alongside the rules. It is not held out. “I need a breather” can still fall through to general. Lexical search requires at least 75% of distinct non-stopword query terms in a passage. Word overlap can miss paraphrases or return a related passage that does not answer the question. The interface labels the file and location so a student can check the excerpt.

One Windows run over 30 in-memory passages measured 0.134 ms median and 0.235 ms p95 for ranking alone. File parsing, HTTP, embeddings and generation are excluded. The vector-store write test substitutes a test double and checks that a failed rebuild leaves the previous collection pointer intact.

## Next experiment

Compare a single Gemini prompt and the graph on the same unseen questions, documents, token limits and model version. Blind-review answers for factual support, task coverage and citation correctness. Record end-to-end median and p95 time, tokens, failures and cost per completed request. Live model quality, semantic recall and comparative cost are unmeasured.
