# ManTra Research Datasets & Annotation Guidelines

> **Phase 2 Notice:** No datasets have been downloaded or generated yet. This directory contains only schemas, provenance documentation, and empty placeholder folders.

## Track A: Public NLU Benchmark Datasets

Public datasets are evaluated **separately** from native ManTra results. Original labels and official splits are preserved without merging into native ManTra scores.

| Dataset | Domain | Original Labels | License / Source | Transformation Policy |
|---|---|---|---|---|
| **CLINC150** | Multi-domain intent + OOS | 150 in-scope intents + `oos` (151 total) | CC BY 3.0 / `clinc_oos` (`plus` / `imbalanced` config) | Preserve official `train`/`validation`/`test` splits and original label IDs; map `oos` explicitly for OOS rejection evaluation. |
| **HWU64** | Home/personal assistant NLU | 64 intents across 18 scenarios | CC BY 4.0 / `xliuhw/NLU-Evaluation-Data` | Preserve original scenario/intent labels and standard split. |
| **BANKING77** | Fine-grained banking NLU | 77 banking intents | CC BY 4.0 / `PolyAI-LDN/task-specific-datasets` | Preserve official `train`/`test` splits and all 77 labels. |
| **SLURP** | Spoken language understanding | Scenario + action pairs (and slots) | CC BY 4.0 / `pswietojanski/slurp` | Preserve official `train`/`devel`/`test` splits; evaluate `(scenario, action)` intent strings verbatim. |

## Track B: Native ManTra Dataset Schema & Annotation Guidelines

Every sample must conform to `research/datasets/schemas/native_mantra_schema.json` with all 17 required fields:
`sample_id`, `utterance`, `conversation_id`, `turn_id`, `true_intent`, `true_entities`, `entity_types`, `category`, `phrasing_style`, `negation`, `ambiguity`, `context_dependency`, `destructive_risk`, `paraphrase_family_id`, `annotation_status`, `annotator_id`, `dataset_split`.

### Annotation Rules
1. **Valid `true_intent`:** Must be one of the 37 verified intents in `research/reports/intent_ontology.json` OR one of the special evaluation labels: `ambiguous`, `oos` (out-of-scope), `multi_step`, `negated_<intent>`.
2. **Ambiguous Commands (`ambiguity: true`):** Underspecified commands (e.g., `"open it"` with empty prior context, `"do the thing"`, `"start"`) must be labeled `ambiguous` and must NOT be guessed.
3. **Out-of-Scope Commands (`true_intent: "oos"`):** Requests outside ManTra's 37-intent Windows desktop automation ontology (e.g., weather, trivia, web checkout) must be labeled `oos` so rejection (`ambiguous`/`unknown`) can be measured fairly.
4. **Multi-Step Commands (`true_intent: "multi_step"`):** Compound utterances containing 2+ sequential actions (e.g., `"create folder work then move report.txt into it"`) must be labeled `multi_step` and tracked separately because `execute_task()` currently dispatches a single intent per call.
5. **Negated Commands (`negation: true`):** Commands containing negation/cancellation markers (`don't`, `do not`, `cancel`, `nevermind`, `abort`, etc.) must be marked `negation: true` and `destructive_risk` reflecting the underlying action.
6. **Context-Dependent Turns (`context_dependency: true`):** Multi-turn sequences sharing a `conversation_id` must have monotonically increasing `turn_id` (`1, 2, ...`) and remain together in the same `dataset_split`.
7. **Paraphrase Families:** All paraphrases of the same underlying command must share a `paraphrase_family_id` and be assigned to the exact same `dataset_split` to prevent train/test leakage.
