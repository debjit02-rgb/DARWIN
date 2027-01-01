# Internal v4 experiment

Compare control against routed candidate using the same local Qwen2.5 7B Instruct V3 digest and options (seed 42, context 4096, temperature 0, output limit 100). Freeze a new private grouped holdout before running. Use both canonical question headers from backend/suite.py. Include ordinary functions with receiver-like names and bound methods with arbitrary receiver names.

Run python -B -m tools.route_v4 to reproduce policy-v4.json. For each arm use tools.route_v4.system(question, arm) or implement its exact prefix rule from the manifest. The candidate field is only for bound inputs. Pass the question verbatim. Both arms need independent calls even when prompts match. No labels, retries, answer parser or fallback during inference. Record actual costs and compare trimmed text exactly.

After checking ledger completeness against the sealed set, call review with (question, control_correct, candidate_correct) triples. Count failed calls as misses and flag failures separately. Any ordinary-function score drift, any loss, absent group or no bound gain vetoes the regression check. Also report raw output differences, invalid answers, paired group uncertainty and costs. Passing this check alone never authorizes promotion.

The v3 public marginals suggest 32 ordinary + 41 bound successes and 3 losses if the runs repeat exactly. This is a post-hoc selection estimate using group labels. It is neither fresh evidence nor a guarantee that group labels match the literal header. The official task may use different inputs.
