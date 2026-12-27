# Project 1: Knowledge Assistant with a measured accuracy report

One file for the whole project: the idea, the steps and the reference details.

- **Part 1** The idea
- **Part 2** The other projects and how they relate
- **Part 3** Working rules for Claude Code
- **Part 4** Stage 1 steps: the engine and its measurements (phases 0 to 6)
- **Part 5** Stage 2 steps: the product (phases 7 to 12)
- **Part 6** Reference: the design details the steps rely on

---

# Part 1. The idea

An assistant that answers questions from a set of documents, shows the exact passage behind each claim, and says "not in the documents" when that is true. This technique is called retrieval-augmented generation (RAG): first *find* the right passages, then let the model answer *only* from them.

```
question -> find the best passages -> model answers from them -> answer + citations
                                                  |
                              evalkit measures how often this is right
```

Beside it we build `evalkit`, a separate package that measures the assistant. Many people can show a chatbot. What we will show is a report: how accurate it is, where it fails, what a question costs, and which popular techniques did not help.

| | Stage 1: the engine | Stage 2: the product |
|---|---|---|
| Documents | FastAPI documentation | Also a fictional company's documents |
| How you use it | Command line | Web page with clickable citations |
| Storage | Plain files, no database | SQLite |
| Result | A measured accuracy report | A public demo and portfolio page |

**Stage 1 succeeds if** one command reproduces every number in the report, every technique has a keep or drop decision backed by data, and Mert can explain each part without notes.

**Stage 2 succeeds if** a stranger can ask a question and click through to the source, and tests show nobody receives text from a document they may not see.

**The project fails if** we tune on the test questions, keep a technique because it is fashionable, or end with code Mert cannot explain.

**Not included:** fine-tuning, agents, scanned documents, billing, real customer data.

---

# Part 2. The other projects and how they relate

The plan is five projects: four main ones and one small side project.

| | Project | What it does | Skills it teaches | Database |
|---|---|---|---|---|
| 1 | **Knowledge Assistant** (this one) | Answers from documents, with citations | Search, evaluation, FastAPI, Docker | None, then SQLite |
| Side | **n8n Automation Pack** | Three small automations that keep working when something goes wrong | n8n, HubSpot, Slack alerts, workflow repair | None |
| 2 | **E-Commerce Integration Hub** | Keeps a shop's systems in sync: store, payments, accounting, shipping and HubSpot | OAuth, webhooks, safe retries, one flow rebuilt in n8n | PostgreSQL |
| 3 | **AI Customer Support Automation** | Reads support messages in Slack, answers or acts, hands over to a person when unsure | Agents by hand, then in LangGraph; MCP; a chat channel | PostgreSQL with pgvector |
| 4 | **Intelligent Invoice Processing** | Extracts invoice data, checks it, sends doubtful cases for review | Scanned documents, validation rules, invoices collected from email with n8n | PostgreSQL |

**Order:** the side project runs alongside stage 1 of this one, in its own folder, and is finished before stage 2 starts. Projects 2, 3 and 4 then follow in that order.

```
Side project: n8n, HubSpot ---> Project 2: integrations ---+
                                                           +--> Project 3: support agent
Project 1: search, citations, evalkit ---------------------+             |
      |                                                                  | human review
      +-------------------> Project 4: invoices <------------------------+
```

- **Side to 2:** the same kind of connection, first in n8n and then in code.
- **1 to 3:** the support agent answers policy questions by calling this project's assistant as a tool, through MCP.
- **1 to 3 and 4:** `evalkit` scores the agent, and is extended to score extracted invoice fields.
- **2 to 3:** the agent looks up orders and takes actions using the integration skills.
- **2 to 4:** approved invoices are sent on to other systems the same way.
- **3 to 4:** both pass uncertain cases to a person.

**What this means now:** two things. `evalkit` stays independent of the assistant, and asking a question stays one clean function and endpoint (steps 3.4 and 8.5), so Project 3 can call it. The MCP part is built in Project 3, not here. Build nothing else for the other projects in this folder. They have no design yet; each gets its own folder and its own design.

---

# Part 3. Working rules for Claude Code

1. Do one numbered step at a time. Explain the idea in plain words, build it, show how to run it, then **stop until I say "next"**.
2. I am here to learn. Where a step says **I write**, give me the function signature and failing tests, let me try, then review. Do not write it for me unless I ask.
3. At the end of each phase, ask me 3 questions to check I understood, then suggest a git commit.
4. Write tests first for anything with behaviour. Tests never call the real API.
5. Run Python with `uv run`. A conda environment is also active in my terminal; do not install into it.
6. Open files with `encoding="utf-8"`. This is Windows and PowerShell.
7. Read the API key from `ANTHROPIC_API_KEY`. Never print it or write it to a file.
8. Before spending API money, show the estimated cost and wait for my yes.
9. Do not run anything on the test questions before phase 6.
10. No database in stage 1, and no RAG framework at any point.
11. If this guide turns out to be wrong, say so and propose a change. Do not work around it quietly.

My computer: Windows 10, 8 GB RAM, Ryzen 5 3500X, GTX 1660 SUPER.

---

# Part 4. Stage 1: the engine

## Phase 0: setup

**Goal:** a working project folder with the documents in it.

- **0.1** Python project created with uv; `anthropic` and `pytest` installed.
- **0.2** API key works from Python.
- **0.3** `.gitignore` covers `.env`, `.venv/` and `data/`.
- **0.4** Folders created as in Part 6.
- **0.5** FastAPI repository in `data/raw/fastapi`, at the commit in Part 6.
- **0.6** `docs/CORPUS.md` records the commit, the MIT licence and 159 English Markdown files.

**Done when:** `uv run pytest` runs and `docs/CORPUS.md` is correct.

## Phase 1: documents

**Goal:** turn the documentation into clean, searchable pieces (chunks).

*Loader*
- **1.1** Choose the pages to include and exclude (Part 6). Show the list and count.
- **1.2** Read one Markdown file into a Page: path, title, text, source URL.
- **1.3** Insert the code examples. Replace each `{* ../../docs_src/... *}` line with the real code. Paths are relative to `docs/en`, not to the page. A missing file raises an error.
- **1.4** Clean the text. Remove template blocks. Keep heading anchors, tips, notes and warnings. Change nothing inside code.
- **1.5** Load everything, save it to `data/`, and confirm no `{* ... *}` lines remain.
  **Mert:** compare 3 pages with the live website, at least one with a lot of code.

*Chunker*
- **1.6** One chunk per section, with its heading path and anchor. Ignore `#` lines inside code blocks.
- **1.7** Count tokens with the embedding model's own tokenizer. Split only sections over its limit, and avoid cutting through code.
- **1.8** Stable ids: the same input always gives the same ids.
- **1.9** Build all chunks. Print the count and the smallest, median and largest sizes.
  **Mert:** read 10 random chunks and note which make no sense alone. Do not fix them yet; that is experiment E1.

**Done when:** all chunks are saved, tests pass, and the notes on the 10 chunks are written down.

## Phase 2: measuring the search

**Goal:** a first search method, and a number that says how good it is.

*Questions*
- **2.1** Define the question format (Part 6) and a checker that confirms every evidence quote exists in its page.
- **2.2** Draft 30 seed questions across the six categories.
  **Mert:** edit them so they sound like a real user.

*Metrics, in `evalkit`*
- **2.3** Match evidence quotes to chunks: a chunk counts if it contains the quote, or most of it when a boundary cuts through it.
- **2.4** **I write** Recall@k: was the evidence in the first k results?
- **2.5** **I write** MRR: how high was the first correct result?
- **2.6** NDCG@10, written by Claude and explained to me.
- **2.7** Test all three against small examples calculated by hand. Add a test that `evalkit` never imports `kb_assistant`.

*Keyword search*
- **2.8** Tokenise text for search. Decide how to treat code names such as `response_model`.
- **2.9** **I write** the BM25 scoring function.
- **2.10** Check its rankings against a reference library.

*First report*
- **2.11** An `eval` command that saves a run file and a report.
- **2.12** **Mert:** read every miss and label its cause (Part 6).

**Done when:** one command prints Recall@5 for BM25 and every miss has a label.

## Phase 3: answering

**Goal:** real answers with citations, and scores for them.

*Answers*
- **3.1** A Claude client with an on-disk response cache, retries with increasing waits, and token and cost logging.
- **3.2** Answers from retrieved chunks, using the API's built-in citations with one text block per chunk.
- **3.3** Refusal: the first line is `NOT_IN_DOCUMENTS` when the answer is not there.
- **3.4** An `ask` command that prints the answer, the cited passages, the time and the cost.
- **3.5** Closed-book run (B0): the same questions with no documents, to see what the model already knows.

*Scoring answers*
- **3.6** Cost estimate and confirmation before any paid run. Look up the judge model's current price here.
- **3.7** Judge for correctness: correct, partly or wrong, with a short reason.
- **3.8** Judge for faithfulness and citation precision.
- **3.9** Missed refusals and false refusals, always reported together.
- **3.10** A paired bootstrap that compares two runs and gives a 95% interval.

**Done when:** a repeated question costs nothing, and comparing a run with itself gives a difference of zero.

## Phase 4: the real question set

**Goal:** questions good enough to trust the results.

- **4.1** Draft up to 150 questions, following the category table.
- **4.2** Reword at least half, as someone would ask who does not know the right term.
- **4.3** Search the whole set of documents for each "not in the documents" question to confirm the answer is absent.
- **4.4** Split into 100 development and 50 test questions, by page and balanced by category.
- **4.5** **Mert:** check all 50 test questions and a sample of the others.
- **4.6** Lock the split. Commit it, and make `eval` refuse the test set without an explicit flag.
- **4.7** Run the development set and pick 40 answers. **Mert:** label them before seeing the judge's scores.
- **4.8** Report agreement and Cohen's kappa. If agreement is under 85%, fix the judge and check it on new answers.
- **4.9** Baseline report (B1): all metrics, BM25, development set.

**Done when:** the baseline is saved and I can name the most common cause of failure.

## Phase 5: experiments

**Goal:** improve the system, keeping only what measurably helps.

**The routine, every time:** predict the result, change one thing, run on the development set, compare with the best so far, read 10 failures, keep or drop, and write the decision in `reports/decisions.md`.

- **5.1** **E1, chunking.** Merge tiny sections and add the heading path to the text. Use the notes from 1.9.
- **5.2** Create embeddings with `sentence-transformers` and save them to a file.
- **5.3** **I write** the vector search in NumPy.
- **5.4** **E2, vector search alone.** Compare by category: where does it beat keywords, and where does it lose?
- **5.5** **I write** reciprocal rank fusion.
- **5.6** **E3, keywords and vectors combined.**
- **5.7** **E4, reranking** the top 30 with a cross-encoder. Measure the added delay.
- **5.8** **E5, query rewriting.** Only if wording is a common cause of failure; otherwise write down why it was skipped.
- **5.9** Choose and freeze the final configuration.

**Done when:** every experiment has a written decision.

## Phase 6: finish stage 1

**Goal:** honest final numbers and a write-up.

- **6.1** Run the test set **once** with the frozen configuration. No changes afterwards.
- **6.2** Report test results next to development results, with intervals.
- **6.3** README: what it does, results table, what did not help, known limits, how to reproduce it.
- **6.4** Clone the project into a new folder and follow the README to check that it works.
- **6.5** **Mert:** explain the whole system aloud without notes.
- **6.6** Re-read Part 5 and change it where the results say so.

**Done when:** a fresh copy reproduces the retrieval numbers.

---

# Part 5. Stage 2: the product

Starts after step 6.6.

## Phase 7: a company's documents

**Goal:** show the engine works on documents no model has ever seen.

- **7.1** Invent the company: name, products, departments, and roles (for example employee, HR, finance).
- **7.2** Write about 40 documents: HR policies, product manuals, support FAQs, internal finance notes.
- **7.3** Plant the hard cases: two versions of a policy, contradictions, tables, restricted files, and a few documents containing instructions aimed at the model.
- **7.4** Export them as a mix of Markdown, Word and PDF.
- **7.5** Loader for Word files.
- **7.6** Loader for PDFs that contain text. Scanned PDFs are rejected with a clear message.
- **7.7** Write 60 questions, including conflicting and restricted ones.
- **7.8** Run the evaluation and compare it with the FastAPI results.

**Done when:** both document sets have a report and the retrieval code did not change.

## Phase 8: backend and database

**Goal:** the engine behind a web API.

- **8.1** Design the SQLite tables: users, roles, documents, document permissions, chunks, question log.
- **8.2** Create them with constraints and a migration script.
- **8.3** FastAPI app with a health check and settings from environment variables.
- **8.4** Login with sessions and safely hashed passwords, using an established library.
- **8.5** Endpoint to ask a question.
- **8.6** Endpoints to list, upload and delete documents, with file type, size and page limits.
- **8.7** Index uploads in the background, with a visible status: waiting, ready or failed.
- **8.8** Log each question with its time and cost.

**Done when:** every endpoint has tests, and a deleted document stops appearing in answers.

## Phase 9: permissions and safety

**Goal:** nobody sees what they should not.

- **9.1** Filter by role **before** ranking, so forbidden text never reaches the reranker or the model.
- **9.2** Give the same reply for a restricted document as for a missing one.
- **9.3** Leak tests: every role asks for restricted content, and the test fails if any appears in answers, citations or errors.
- **9.4** Break the filter on purpose and confirm that the tests fail. Then restore it.
- **9.5** Hostile documents: treat document text as data only, give the model no tools, and escape content before display. Test with the planted instructions.
- **9.6** Conflicts: when sources disagree, show both and name the newer one by effective date.

**Done when:** leak and hostile-document tests pass for every role.

## Phase 10: interface

**Goal:** a page a stranger can use without instructions. Plain HTML and JavaScript.

- **10.1** Question box and answer.
- **10.2** Streamed answers.
- **10.3** Clickable citations that open the source passage, highlighted.
- **10.4** Clear states for loading, errors and "not in the documents".
- **10.5** Login, document list and upload with status.
- **10.6** Results page built from the report files, so it cannot disagree with them.
- **10.7** **Mert:** watch someone else use it without helping, and fix what confuses them.

**Done when:** that person gets an answer and opens a source without help.

## Phase 11: packaging and demo

**Goal:** it runs anywhere, and safely in public.

- **11.1** Dockerfile with the CPU version of PyTorch.
- **11.2** One command starts everything. If 8 GB of RAM is too little, build in GitHub Actions.
- **11.3** Run the tests automatically on every push.
- **11.4** Demo mode: sample documents only, uploads off, ready-made demo users for each role.
- **11.5** Limits: questions per visitor and a daily spending cap, plus a limit in the Claude Console.
- **11.6** Choose a host, store the key in its secret settings, and deploy.
- **11.7** Check the live demo from a phone and another network, including the limits.

**Done when:** the public link works and the limits stop excess use.

## Phase 12: portfolio

**Goal:** turn the work into proof for clients.

- **12.1** Portfolio page: the problem, the measured result, two honest failures, the demo link.
- **12.2** A short screen recording.
- **12.3** A sample accuracy report, laid out as a client would receive it.
- **12.4** Clean up the GitHub repository and check its whole history for secrets before making it public.
- **12.5** Publish the RAG gig and start applying for small jobs.
- **12.6** Write down what to do differently in Project 2, then design it.

**Done when:** the gig is live and links to the demo and the report.

---

# Part 6. Reference

## Folder layout

```
src/kb_assistant/   loader, chunker, search, answers, command line
src/evalkit/        metrics, judge, statistics, reports (never imports kb_assistant)
configs/            one file per experiment
eval/               questions, split, hand labels
reports/            results and decisions.md
docs/               this guide, CORPUS.md
tests/
data/               documents, indexes, API cache (not in git)
```

`evalkit` reads only a questions file and a run file, so it can score any system.

## The documents

FastAPI repository, commit `7cc661ea2f63568045e62e654fb1f5dc7beabc71`, MIT licence, 159 English Markdown files, about 168,500 words.

| Finding | Decision |
|---|---|
| `release-notes.md` is a third of all the text | Exclude |
| `reference/` holds 24 near-empty stubs | Exclude, and say so in the README |
| `_llm-test.md` is a translation test page | Exclude |
| 451 code examples are links to separate files | Insert the real code |
| Many headings have a fixed anchor, such as `{ #automatic-docs }` | Use it for citation links |
| Sections are short: median 72 words before code is added | Tiny sections are the likely weakness, so test chunking first |

Included: `tutorial/`, `advanced/`, `how-to/`, `deployment/` and the top-level concept pages.

## Data shapes

| Shape | Fields |
|---|---|
| Page | path, title, text, source URL |
| Chunk | id, page path, heading path, anchor, text, token count |
| Question | id, text, category, difficulty, expected (answer or refuse), reference answer, evidence (page + exact quote) |
| Run record | question id, ranked chunks, answer, citations, refused or not, time per stage, tokens, cost, config, models, prompt version, git commit |

Evidence is stored as quoted text, not chunk ids, so changing the chunking never breaks the questions.

## Tools

| Part | Choice | Why |
|---|---|---|
| Keyword search | Our own BM25 | Small enough to learn from, hard to beat |
| Embeddings | `BAAI/bge-small-en-v1.5` through `sentence-transformers` | Small, runs on the CPU |
| Vector storage | NumPy file | A few thousand chunks need no database |
| Combining | Reciprocal rank fusion | One setting, no score scaling |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Runs on the CPU |
| Answers | `claude-haiku-5-5` | Low cost |
| Judge | `claude-sonnet-5-6` | Stronger than the model it judges |

Model names live in config files. Check each local model's licence, size and token limit before use. The API's citations cannot be combined with structured JSON output, which is why refusals use a fixed first line.

**Cost:** at the Haiku 5.5 price found in December 2026 ($0.10 per million input tokens, $0.50 output), 100 questions with 3,500 tokens in and 300 out cost about $0.05. The judge costs more.

## Question categories

| Category | Of 150 | What it tests |
|---|---|---|
| Direct fact | 35 | One section holds the answer |
| Code | 30 | The answer is in a code example |
| Concept | 25 | Explanation rather than lookup |
| Multi-section | 20 | Needs two or more passages |
| Easily confused | 15 | Similar features, such as `Query` and `Path` |
| Not in the documents | 25 | Plausible but absent; must be refused |

## Metrics

| Metric | In plain words |
|---|---|
| **Recall@5** (main), Recall@10 | Did we find the evidence? |
| MRR, NDCG@10 | How near the top was it? |
| Correctness | Does the answer match the reference? |
| Faithfulness | Is every claim supported by the retrieved text? |
| Citation precision | Does each cited passage support its claim? |
| Missed refusals | Answered when it should have refused |
| False refusals | Refused when the answer was there |
| P50 and P95 time, cost per question | Is it usable and affordable? |

## Causes of failure

Use one label per failure: not in the index; found but ranked too low; found but answered wrongly; should have refused; refused wrongly; bad question.

## Keep or drop

Keep a change if Recall@5 improves, the 95% interval of the difference is above zero, and the P95 time is still acceptable. If the interval includes zero, prefer the simpler system. With 100 questions and a score near 80%, the uncertainty is about 8 points either way, so small gains mean little.

## Why there is a closed-book run

Claude has already seen FastAPI in training. It can answer correctly even when our search found nothing, which would hide bad search. The closed-book run shows how much it knows without us, and faithfulness is scored separately from correctness for the same reason.
