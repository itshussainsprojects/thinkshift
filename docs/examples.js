// MockProvider snapshots for the three comparison presets.
const DATA = {"storyboard": {"key": "storyboard", "title": "Short-Film Script & Storyboard", "subtitle": "LOW beats → MED script → MED 6-shot storyboard → HIGH isolated director review → parallel MED→HIGH shot patch", "task": "Create a 30-second neo-noir short film script and 6-shot storyboard: during a stormy harbor blackout, retiring lighthouse keeper Mina (in a drenched yellow raincoat) must relay one final Morse signal with her brass lantern to guide a stranded ferry home.", "stage_id": "storyboard", "item_field": "shots", "global_invariants": ["Setting stays strictly in a stormy blackout night harbor — never switch to daylight or calm weather.", "Protagonist Mina wears a drenched yellow raincoat and carries a dented brass lantern throughout.", "Emotional arc must resolve via the ferry answering Mina's manual Morse flashes across the breakwater."], "trace": {"pipeline_name": "short-film-storyboard", "run_id": "d8efa4", "strategy": "thinkshift", "status": "approved", "rework_rounds": 1, "total_usage": {"input_tokens": 15640, "output_tokens": 4865, "thought_tokens": 9991, "latency_ms": 22820.5, "cost_usd": 0.143831}, "baseline_all_high_cost_usd": 0.182138, "baseline_all_high_latency_ms": 26497.25, "cost_savings_pct": 21.0, "latency_savings_pct": 13.9, "final_verdict": {"decision": "approve", "score": 9.4, "summary": "All 6 shots maintain strict night-storm continuity, coherent camera grammar, and clear emotional payoff.", "issues": []}, "steps": [{"step_index": 1, "stage_id": "beat_sheet", "kind": "stage", "role": "Story Architect", "model": "mock/fast-tier", "effort": "low", "escalated_from": null, "round_index": 0, "context_isolated": false, "patched_targets": [], "status": "ok", "detail": "ok", "usage": {"input_tokens": 1100, "output_tokens": 560, "thought_tokens": 260, "latency_ms": 1550.0, "cost_usd": 0.001259}, "verdict": null}, {"step_index": 2, "stage_id": "script", "kind": "stage", "role": "Screenwriter", "model": "mock/balanced-tier", "effort": "medium", "escalated_from": null, "round_index": 0, "context_isolated": false, "patched_targets": [], "status": "ok", "detail": "ok", "usage": {"input_tokens": 2150, "output_tokens": 1180, "thought_tokens": 1050, "latency_ms": 4400.0, "cost_usd": 0.009748}, "verdict": null}, {"step_index": 3, "stage_id": "storyboard", "kind": "stage", "role": "Cinematographer", "model": "mock/balanced-tier", "effort": "medium", "escalated_from": null, "round_index": 0, "context_isolated": false, "patched_targets": [], "status": "ok", "detail": "6 shots", "usage": {"input_tokens": 2150, "output_tokens": 1180, "thought_tokens": 1050, "latency_ms": 4400.0, "cost_usd": 0.009748}, "verdict": null}, {"step_index": 4, "stage_id": "director_gate", "kind": "review", "role": "Lead Film Director", "model": "mock/lead-reviewer", "effort": "high", "escalated_from": null, "round_index": 0, "context_isolated": true, "patched_targets": [], "status": "rejected", "detail": "2 blockers (6.4)", "usage": {"input_tokens": 3360, "output_tokens": 579, "thought_tokens": 2668, "latency_ms": 5390.0, "cost_usd": 0.0414855}, "verdict": {"decision": "reject", "score": 6.4, "summary": "Rejected with 2 continuity/narrative blocker(s); targeted rework required.", "issues": [{"target": "shots[2]", "rule": "continuity", "severity": "blocker", "reason": "Wardrobe & time-of-day break: dry trench coat / sunlit gallery contradicts drenched yellow raincoat night storm.", "fix_hint": "Keep Mina in the drenched yellow raincoat inside the storm-lashed lantern room with the rusted manual lever snapping."}, {"target": "shots[4]", "rule": "emotional_arc", "severity": "blocker", "reason": "Skips Beat #4 climax with sudden daylight dock and unmotivated 360 whip spin.", "fix_hint": "Show the ferry answering Mina's Morse pulses across the dark stormy channel with a steady telephoto maritime shot."}]}}, {"step_index": 5, "stage_id": "storyboard", "kind": "patch", "role": "Cinematographer", "model": "mock/lead-reviewer", "effort": "high", "escalated_from": "medium", "round_index": 1, "context_isolated": false, "patched_targets": ["shots[2]", "shots[4]"], "status": "patched", "detail": "fixed 2/6 shots (parallel)", "usage": {"input_tokens": 4160, "output_tokens": 1048, "thought_tokens": 3496, "latency_ms": 4116.0, "cost_usd": 0.056864}, "verdict": null}, {"step_index": 6, "stage_id": "director_gate", "kind": "review", "role": "Lead Film Director", "model": "mock/lead-reviewer", "effort": "high", "escalated_from": null, "round_index": 1, "context_isolated": true, "patched_targets": [], "status": "approved", "detail": "PASS (9.4)", "usage": {"input_tokens": 2720, "output_tokens": 318, "thought_tokens": 1467, "latency_ms": 2964.5000000000005, "cost_usd": 0.0247265}, "verdict": {"decision": "approve", "score": 9.4, "summary": "All 6 shots maintain strict night-storm continuity, coherent camera grammar, and clear emotional payoff.", "issues": []}}], "artifacts": {"beat_sheet": {"title": "The Last Lantern", "logline": "In a rain-soaked harbor town on blackout night, a retiring lighthouse keeper relays one final Morse signal to guide a stranded ferry home.", "beats": [{"beat_number": 1, "name": "Blackout Alarm", "summary": "Storm kills harbor grid; Mina grabs her soaked yellow raincoat and brass lantern."}, {"beat_number": 2, "name": "The Spiral Climb", "summary": "Mina climbs the leaking lighthouse stairs as distant ferry foghorns echo."}, {"beat_number": 3, "name": "Broken Shutter", "summary": "The main Fresnel shutter jams; Mina risks manually pulsing the backup brass lantern."}, {"beat_number": 4, "name": "Harbor Response", "summary": "The ferry answers with three horn blasts and turns safely into the channel."}]}, "script": {"title": "The Last Lantern", "scenes": [{"scene_number": 1, "heading": "EXT. HARBOR PIER - NIGHT (HEAVY RAIN)", "action": "Harbor floodlights snap dark. MINA (62), in a drenched yellow raincoat, ignites a dented brass lantern.", "dialogue": "MINA: Grid's gone. Forty passengers still outside the breakwater."}, {"scene_number": 2, "heading": "INT. LIGHTHOUSE LANTERN ROOM - NIGHT", "action": "Rain lashes the curved glass. Mina pulls the rusted shutter lever—it snaps clean off. She lifts the brass lantern to the window.", "dialogue": "MINA: Old steel quits. Steady hands don't."}, {"scene_number": 3, "heading": "EXT. BREAKWATER CHANNEL - NIGHT", "action": "Through sheets of rain, rhythmic warm flashes cut across the black water. The ferry's searchlight swings in reply.", "dialogue": "FERRY CAPTAIN (V.O. RADIO): Copy your bearing, Keeper. Coming home."}]}, "storyboard": {"title": "The Last Lantern", "total_duration_sec": 28.5, "shots": [{"shot_number": 1, "framing": "Wide establishing shot", "camera_move": "Slow crane down through heavy rain", "visual": "Blackout sweeps across the harbor pier; Mina stands by the jetty in a drenched yellow raincoat lighting a dented brass lantern.", "wardrobe_props": "Drenched yellow raincoat, lit brass lantern", "audio_cue": "Transformer pop, pouring rain, distant ferry foghorn", "duration_sec": 5.0}, {"shot_number": 2, "framing": "Medium tracking shot", "camera_move": "Handheld follow up spiral iron stairs", "visual": "Mina climbs breathlessly; water drips off her yellow raincoat hem while warm lantern light strobes across wet stone walls.", "wardrobe_props": "Drenched yellow raincoat, lit brass lantern", "audio_cue": "Clanging boots, whistling gale, second urgent foghorn", "duration_sec": 4.5}, {"shot_number": 3, "framing": "Close-up", "camera_move": "Tight push-in on hands", "visual": "Inside the storm-lashed lantern room, rain streams off Mina's drenched yellow raincoat sleeves as she yanks the rusted Fresnel shutter lever—it snaps clean off.", "wardrobe_props": "Drenched yellow raincoat, snapped iron lever, lit brass lantern", "audio_cue": "Rusted bolt shearing, rain hammering curved glass", "duration_sec": 4.0}, {"shot_number": 4, "framing": "Extreme close-up", "camera_move": "Locked-off lens with rain droplets on glass", "visual": "Mina raises the dented brass lantern against the rain-streaked pane and shutters the flame with her palm in crisp Morse cadence.", "wardrobe_props": "Drenched yellow raincoat cuff, dented brass lantern", "audio_cue": "Rhythmic click of lantern shutter, steady breathing", "duration_sec": 4.5}, {"shot_number": 5, "framing": "Extreme wide maritime shot", "camera_move": "Steady telephoto hold across black waves", "visual": "Across black storm-tossed waves, Mina's warm brass pulses pierce the rain; the ferry's searchlight swings in reply and turns safely into the channel.", "wardrobe_props": "Ferry bridge searchlight, rhythmic warm lighthouse pulses", "audio_cue": "Radio crackle: 'Copy your bearing, Keeper. Coming home.' + three horn blasts", "duration_sec": 5.5}, {"shot_number": 6, "framing": "Medium close-up", "camera_move": "Gentle pull-back from lantern room window", "visual": "Exhausted Mina lowers the warm brass lantern in her wet yellow raincoat, watching the ferry lights glide safely past the breakwater.", "wardrobe_props": "Drenched yellow raincoat, warm brass lantern", "audio_cue": "Softening rain, warm low cello sustain", "duration_sec": 5.0}]}}}, "benchmark": {"pipeline_name": "short-film-storyboard", "task_preview": "Create a 30-second neo-noir short film script and 6-shot storyboard: during a stormy harbor bla…", "rows": [{"strategy": "all-low", "status": "FAIL", "eval_score": 5.0, "blockers_remaining": 3, "rework_rounds": 0, "input_tokens": 3300, "output_tokens": 1680, "thought_tokens": 780, "latency_ms": 4650.0, "cost_usd": 0.003777}, {"strategy": "all-high", "status": "PASS", "eval_score": 9.0, "blockers_remaining": 0, "rework_rounds": 0, "input_tokens": 9600, "output_tokens": 4140, "thought_tokens": 13800, "latency_ms": 29400.0, "cost_usd": 0.20949}, {"strategy": "thinkshift", "status": "PASS", "eval_score": 9.4, "blockers_remaining": 0, "rework_rounds": 1, "input_tokens": 13560, "output_tokens": 4562, "thought_tokens": 8979, "latency_ms": 23996.5, "cost_usd": 0.1254475}]}, "items": [{"index": 0, "label": "shots[0]", "patched": false, "before": {"shot_number": 1, "framing": "Wide establishing shot", "camera_move": "Slow crane down through heavy rain", "visual": "Blackout sweeps across the harbor pier; Mina stands by the jetty in a drenched yellow raincoat lighting a dented brass lantern.", "wardrobe_props": "Drenched yellow raincoat, lit brass lantern", "audio_cue": "Transformer pop, pouring rain, distant ferry foghorn", "duration_sec": 5.0}, "after": {"shot_number": 1, "framing": "Wide establishing shot", "camera_move": "Slow crane down through heavy rain", "visual": "Blackout sweeps across the harbor pier; Mina stands by the jetty in a drenched yellow raincoat lighting a dented brass lantern.", "wardrobe_props": "Drenched yellow raincoat, lit brass lantern", "audio_cue": "Transformer pop, pouring rain, distant ferry foghorn", "duration_sec": 5.0}}, {"index": 1, "label": "shots[1]", "patched": false, "before": {"shot_number": 2, "framing": "Medium tracking shot", "camera_move": "Handheld follow up spiral iron stairs", "visual": "Mina climbs breathlessly; water drips off her yellow raincoat hem while warm lantern light strobes across wet stone walls.", "wardrobe_props": "Drenched yellow raincoat, lit brass lantern", "audio_cue": "Clanging boots, whistling gale, second urgent foghorn", "duration_sec": 4.5}, "after": {"shot_number": 2, "framing": "Medium tracking shot", "camera_move": "Handheld follow up spiral iron stairs", "visual": "Mina climbs breathlessly; water drips off her yellow raincoat hem while warm lantern light strobes across wet stone walls.", "wardrobe_props": "Drenched yellow raincoat, lit brass lantern", "audio_cue": "Clanging boots, whistling gale, second urgent foghorn", "duration_sec": 4.5}}, {"index": 2, "label": "shots[2]", "patched": true, "before": {"shot_number": 3, "framing": "Medium shot", "camera_move": "Static shot", "visual": "Inside a dry sunlit gallery, Mina in a crisp dry trench coat casually flips a modern digital switch.", "wardrobe_props": "Dry beige trench coat, digital console", "audio_cue": "Rusted bolt shearing, rain hammering glass", "duration_sec": 4.0}, "after": {"shot_number": 3, "framing": "Close-up", "camera_move": "Tight push-in on hands", "visual": "Inside the storm-lashed lantern room, rain streams off Mina's drenched yellow raincoat sleeves as she yanks the rusted Fresnel shutter lever—it snaps clean off.", "wardrobe_props": "Drenched yellow raincoat, snapped iron lever, lit brass lantern", "audio_cue": "Rusted bolt shearing, rain hammering curved glass", "duration_sec": 4.0}}, {"index": 3, "label": "shots[3]", "patched": false, "before": {"shot_number": 4, "framing": "Extreme close-up", "camera_move": "Locked-off lens with rain droplets on glass", "visual": "Mina raises the dented brass lantern against the rain-streaked pane and shutters the flame with her palm in crisp Morse cadence.", "wardrobe_props": "Drenched yellow raincoat cuff, dented brass lantern", "audio_cue": "Rhythmic click of lantern shutter, steady breathing", "duration_sec": 4.5}, "after": {"shot_number": 4, "framing": "Extreme close-up", "camera_move": "Locked-off lens with rain droplets on glass", "visual": "Mina raises the dented brass lantern against the rain-streaked pane and shutters the flame with her palm in crisp Morse cadence.", "wardrobe_props": "Drenched yellow raincoat cuff, dented brass lantern", "audio_cue": "Rhythmic click of lantern shutter, steady breathing", "duration_sec": 4.5}}, {"index": 4, "label": "shots[4]", "patched": true, "before": {"shot_number": 5, "framing": "Unmotivated drone spin", "camera_move": "Fast 360-degree whip spin", "visual": "The ferry is already docked in calm morning fog while Mina smiles from the parking lot.", "wardrobe_props": "Calm daylight dock, parked cars", "audio_cue": "Radio crackle: 'Copy your bearing, Keeper. Coming home.' + three horn blasts", "duration_sec": 5.5}, "after": {"shot_number": 5, "framing": "Extreme wide maritime shot", "camera_move": "Steady telephoto hold across black waves", "visual": "Across black storm-tossed waves, Mina's warm brass pulses pierce the rain; the ferry's searchlight swings in reply and turns safely into the channel.", "wardrobe_props": "Ferry bridge searchlight, rhythmic warm lighthouse pulses", "audio_cue": "Radio crackle: 'Copy your bearing, Keeper. Coming home.' + three horn blasts", "duration_sec": 5.5}}, {"index": 5, "label": "shots[5]", "patched": false, "before": {"shot_number": 6, "framing": "Medium close-up", "camera_move": "Gentle pull-back from lantern room window", "visual": "Exhausted Mina lowers the warm brass lantern in her wet yellow raincoat, watching the ferry lights glide safely past the breakwater.", "wardrobe_props": "Drenched yellow raincoat, warm brass lantern", "audio_cue": "Softening rain, warm low cello sustain", "duration_sec": 5.0}, "after": {"shot_number": 6, "framing": "Medium close-up", "camera_move": "Gentle pull-back from lantern room window", "visual": "Exhausted Mina lowers the warm brass lantern in her wet yellow raincoat, watching the ferry lights glide safely past the breakwater.", "wardrobe_props": "Drenched yellow raincoat, warm brass lantern", "audio_cue": "Softening rain, warm low cello sustain", "duration_sec": 5.0}}]}, "api-spec": {"key": "api-spec", "title": "Billing Ledger API Spec Review", "subtitle": "LOW requirements → MED 4-endpoint API spec → HIGH isolated architect review → parallel MED→HIGH endpoint patch", "task": "Design a v1 REST API specification for a production billing-ledger service supporting account lookup, charges, refunds, and immutable ledger listing.", "stage_id": "api_spec", "item_field": "endpoints", "global_invariants": ["All money-moving write endpoints must require an Idempotency-Key header.", "All list/collection GET endpoints must enforce bounded cursor pagination (max 100)."], "trace": {"pipeline_name": "api-spec-review", "run_id": "7dfdd9", "strategy": "thinkshift", "status": "approved", "rework_rounds": 1, "total_usage": {"input_tokens": 13490, "output_tokens": 3685, "thought_tokens": 8941, "latency_ms": 18420.5, "cost_usd": 0.134083}, "baseline_all_high_cost_usd": 0.125369, "baseline_all_high_latency_ms": 17939.25, "cost_savings_pct": -7.0, "latency_savings_pct": -2.7, "final_verdict": {"decision": "approve", "score": 9.3, "summary": "All money-moving endpoints enforce idempotency and list endpoints use bounded cursor pagination.", "issues": []}, "steps": [{"step_index": 1, "stage_id": "requirements", "kind": "stage", "role": "Product Analyst", "model": "mock/fast-tier", "effort": "low", "escalated_from": null, "round_index": 0, "context_isolated": false, "patched_targets": [], "status": "ok", "detail": "ok", "usage": {"input_tokens": 1100, "output_tokens": 560, "thought_tokens": 260, "latency_ms": 1550.0, "cost_usd": 0.001259}, "verdict": null}, {"step_index": 2, "stage_id": "api_spec", "kind": "stage", "role": "Backend Engineer", "model": "mock/balanced-tier", "effort": "medium", "escalated_from": null, "round_index": 0, "context_isolated": false, "patched_targets": [], "status": "ok", "detail": "4 endpoints", "usage": {"input_tokens": 2150, "output_tokens": 1180, "thought_tokens": 1050, "latency_ms": 4400.0, "cost_usd": 0.009748}, "verdict": null}, {"step_index": 3, "stage_id": "architect_gate", "kind": "review", "role": "Principal API Architect", "model": "mock/lead-reviewer", "effort": "high", "escalated_from": null, "round_index": 0, "context_isolated": true, "patched_targets": [], "status": "rejected", "detail": "2 blockers (6.2)", "usage": {"input_tokens": 3360, "output_tokens": 579, "thought_tokens": 2668, "latency_ms": 5390.0, "cost_usd": 0.0414855}, "verdict": {"decision": "reject", "score": 6.2, "summary": "Rejected with 2 API safety blocker(s).", "issues": [{"target": "endpoints[1]", "rule": "idempotency", "severity": "blocker", "reason": "Money-moving endpoint /v1/charges omits mandatory Idempotency-Key protection.", "fix_hint": "Set idempotency_required=True and document Idempotency-Key header in summary."}, {"target": "endpoints[3]", "rule": "pagination", "severity": "blocker", "reason": "List endpoint /v1/ledger/entries returns unbounded rows, risking OOM under large ledgers.", "fix_hint": "Switch pagination to 'cursor (max 100)'."}]}}, {"step_index": 4, "stage_id": "api_spec", "kind": "patch", "role": "Backend Engineer", "model": "mock/lead-reviewer", "effort": "high", "escalated_from": "medium", "round_index": 1, "context_isolated": false, "patched_targets": ["endpoints[1]", "endpoints[3]"], "status": "patched", "detail": "fixed 2/4 endpoints (parallel)", "usage": {"input_tokens": 4160, "output_tokens": 1048, "thought_tokens": 3496, "latency_ms": 4116.0, "cost_usd": 0.056864}, "verdict": null}, {"step_index": 5, "stage_id": "architect_gate", "kind": "review", "role": "Principal API Architect", "model": "mock/lead-reviewer", "effort": "high", "escalated_from": null, "round_index": 1, "context_isolated": true, "patched_targets": [], "status": "approved", "detail": "PASS (9.3)", "usage": {"input_tokens": 2720, "output_tokens": 318, "thought_tokens": 1467, "latency_ms": 2964.5000000000005, "cost_usd": 0.0247265}, "verdict": {"decision": "approve", "score": 9.3, "summary": "All money-moving endpoints enforce idempotency and list endpoints use bounded cursor pagination.", "issues": []}}], "artifacts": {"requirements": {"service_name": "billing-ledger-api", "core_entities": ["Account", "Charge", "Refund", "LedgerEntry"], "non_functional_rules": ["All write endpoints that move money must require Idempotency-Key header.", "All list endpoints must enforce cursor pagination with bounded limit."]}, "api_spec": {"service_name": "billing-ledger-api", "version": "v1", "endpoints": [{"method": "GET", "path": "/v1/accounts/{account_id}", "summary": "Fetch account balance and status", "idempotency_required": false, "pagination": "none", "auth_scope": "billing:read"}, {"method": "POST", "path": "/v1/charges", "summary": "Create a customer charge (requires Idempotency-Key header)", "idempotency_required": true, "pagination": "none", "auth_scope": "billing:write"}, {"method": "POST", "path": "/v1/refunds", "summary": "Issue a partial or full refund", "idempotency_required": true, "pagination": "none", "auth_scope": "billing:write"}, {"method": "GET", "path": "/v1/ledger/entries", "summary": "List immutable ledger entries with cursor pagination", "idempotency_required": false, "pagination": "cursor (max 100)", "auth_scope": "billing:read"}]}}}, "benchmark": {"pipeline_name": "api-spec-review", "task_preview": "Design a v1 REST API specification for a production billing-ledger service supporting account l…", "rows": [{"strategy": "all-low", "status": "FAIL", "eval_score": 4.7, "blockers_remaining": 3, "rework_rounds": 0, "input_tokens": 2200, "output_tokens": 1120, "thought_tokens": 520, "latency_ms": 3100.0, "cost_usd": 0.002518}, {"strategy": "all-high", "status": "PASS", "eval_score": 8.9, "blockers_remaining": 0, "rework_rounds": 0, "input_tokens": 6400, "output_tokens": 2760, "thought_tokens": 9200, "latency_ms": 19600.0, "cost_usd": 0.13966}, {"strategy": "thinkshift", "status": "PASS", "eval_score": 9.3, "blockers_remaining": 0, "rework_rounds": 1, "input_tokens": 11410, "output_tokens": 3382, "thought_tokens": 7929, "latency_ms": 19596.5, "cost_usd": 0.1156995}]}, "items": [{"index": 0, "label": "endpoints[0]", "patched": false, "before": {"method": "GET", "path": "/v1/accounts/{account_id}", "summary": "Fetch account balance and status", "idempotency_required": false, "pagination": "none", "auth_scope": "billing:read"}, "after": {"method": "GET", "path": "/v1/accounts/{account_id}", "summary": "Fetch account balance and status", "idempotency_required": false, "pagination": "none", "auth_scope": "billing:read"}}, {"index": 1, "label": "endpoints[1]", "patched": true, "before": {"method": "POST", "path": "/v1/charges", "summary": "Create a customer charge", "idempotency_required": false, "pagination": "none", "auth_scope": "billing:write"}, "after": {"method": "POST", "path": "/v1/charges", "summary": "Create a customer charge (requires Idempotency-Key header)", "idempotency_required": true, "pagination": "none", "auth_scope": "billing:write"}}, {"index": 2, "label": "endpoints[2]", "patched": false, "before": {"method": "POST", "path": "/v1/refunds", "summary": "Issue a partial or full refund", "idempotency_required": true, "pagination": "none", "auth_scope": "billing:write"}, "after": {"method": "POST", "path": "/v1/refunds", "summary": "Issue a partial or full refund", "idempotency_required": true, "pagination": "none", "auth_scope": "billing:write"}}, {"index": 3, "label": "endpoints[3]", "patched": true, "before": {"method": "GET", "path": "/v1/ledger/entries", "summary": "List immutable ledger entries", "idempotency_required": false, "pagination": "unbounded", "auth_scope": "billing:read"}, "after": {"method": "GET", "path": "/v1/ledger/entries", "summary": "List immutable ledger entries with cursor pagination", "idempotency_required": false, "pagination": "cursor (max 100)", "auth_scope": "billing:read"}}]}};
DATA["release-notes"] = {"key": "release-notes", "title": "Product Release Notes", "subtitle": "LOW angles -> MED draft -> HIGH fact check -> fix one inaccurate claim.", "task": "Write three release notes for customers using the confirmed product facts.", "stage_id": "notes", "item_field": "lines", "global_invariants": ["Search is faster for everyone. Offline access is limited to Pro. CSV export is unchanged.", "Keep the three entries in the order search, offline access, CSV export."], "trace": {"pipeline_name": "release-notes", "run_id": "251d88", "strategy": "thinkshift", "status": "approved", "rework_rounds": 1, "total_usage": {"input_tokens": 11410, "output_tokens": 3161, "thought_tokens": 7193, "latency_ms": 18420.5, "cost_usd": 0.105651}, "baseline_all_high_cost_usd": 0.125369, "baseline_all_high_latency_ms": 17939.25, "cost_savings_pct": 15.7, "latency_savings_pct": -2.7, "final_verdict": {"decision": "approve", "score": 9.0, "summary": "[MOCK] All three facts match.", "issues": []}, "steps": [{"step_index": 1, "stage_id": "brief", "kind": "stage", "role": "Product editor", "model": "mock/fast-tier", "effort": "low", "escalated_from": null, "round_index": 0, "context_isolated": false, "patched_targets": [], "status": "ok", "detail": "ok", "usage": {"input_tokens": 1100, "output_tokens": 560, "thought_tokens": 260, "latency_ms": 1550.0, "cost_usd": 0.001259}, "verdict": null, "attempts": 1}, {"step_index": 2, "stage_id": "notes", "kind": "stage", "role": "Release writer", "model": "mock/balanced-tier", "effort": "medium", "escalated_from": null, "round_index": 0, "context_isolated": false, "patched_targets": [], "status": "ok", "detail": "3 lines", "usage": {"input_tokens": 2150, "output_tokens": 1180, "thought_tokens": 1050, "latency_ms": 4400.0, "cost_usd": 0.009748}, "verdict": null, "attempts": 1}, {"step_index": 3, "stage_id": "editor_gate", "kind": "review", "role": "Fact checker", "model": "mock/lead-reviewer", "effort": "high", "escalated_from": null, "round_index": 0, "context_isolated": true, "patched_targets": [], "status": "rejected", "detail": "1 blockers (6.0)", "usage": {"input_tokens": 3360, "output_tokens": 579, "thought_tokens": 2668, "latency_ms": 5390.0, "cost_usd": 0.0414855}, "verdict": {"decision": "reject", "score": 6.0, "summary": "[MOCK] One unsupported claim.", "issues": [{"target": "lines[1]", "rule": "eligibility", "severity": "blocker", "reason": "The draft promises offline access to everyone.", "fix_hint": "Specify that only Pro users get offline access."}]}, "attempts": 1}, {"step_index": 4, "stage_id": "notes", "kind": "patch", "role": "Release writer", "model": "mock/lead-reviewer", "effort": "high", "escalated_from": "medium", "round_index": 1, "context_isolated": false, "patched_targets": ["lines[1]"], "status": "patched", "detail": "fixed 1/3 lines", "usage": {"input_tokens": 2080, "output_tokens": 524, "thought_tokens": 1748, "latency_ms": 4116.0, "cost_usd": 0.028432}, "verdict": null, "attempts": 1}, {"step_index": 5, "stage_id": "editor_gate", "kind": "review", "role": "Fact checker", "model": "mock/lead-reviewer", "effort": "high", "escalated_from": null, "round_index": 1, "context_isolated": true, "patched_targets": [], "status": "approved", "detail": "PASS (9.0)", "usage": {"input_tokens": 2720, "output_tokens": 318, "thought_tokens": 1467, "latency_ms": 2964.5000000000005, "cost_usd": 0.0247265}, "verdict": {"decision": "approve", "score": 9.0, "summary": "[MOCK] All three facts match.", "issues": []}, "attempts": 1}], "artifacts": {"brief": {"angles": ["Lead with the benefit.", "Lead with who gets the update."]}, "notes": {"lines": [{"text": "Search is faster for everyone."}, {"text": "Offline access is available only on Pro."}, {"text": "CSV export is unchanged."}]}}}, "benchmark": {"pipeline_name": "release-notes", "task_preview": "Write three release notes for customers using the confirmed product facts.", "rows": [{"strategy": "all-low", "status": "FAIL", "eval_score": 6.0, "blockers_remaining": 1, "rework_rounds": 0, "input_tokens": 2200, "output_tokens": 1120, "thought_tokens": 520, "latency_ms": 3100.0, "cost_usd": 0.002518}, {"strategy": "all-high", "status": "PASS", "eval_score": 9.0, "blockers_remaining": 0, "rework_rounds": 0, "input_tokens": 6400, "output_tokens": 2760, "thought_tokens": 9200, "latency_ms": 19600.0, "cost_usd": 0.13966}, {"strategy": "thinkshift", "status": "PASS", "eval_score": 9.0, "blockers_remaining": 0, "rework_rounds": 1, "input_tokens": 11410, "output_tokens": 3161, "thought_tokens": 7193, "latency_ms": 18420.5, "cost_usd": 0.105651}]}, "items": [{"index": 0, "label": "Line 1", "patched": false, "before": {"text": "Search is faster for everyone."}, "after": {"text": "Search is faster for everyone."}}, {"index": 1, "label": "Line 2", "patched": true, "before": {"text": "Offline access is available to everyone."}, "after": {"text": "Offline access is available only on Pro."}}, {"index": 2, "label": "Line 3", "patched": false, "before": {"text": "CSV export is unchanged."}, "after": {"text": "CSV export is unchanged."}}]};
const SNIPPETS = {
  yaml: `# Run the bundled YAML example — zero Python code, no clone required
uvx --from git+https://github.com/zh683/thinkshift@v0.5.0 thinkshift run --example release-notes --task "Write customer release notes" --async`,
  agents: `# 1. Install Zero-Key Native Subagent Plugin for Antigravity (no API key needed):
thinkshift setup antigravity --install --skill-only

# 2. Full Antigravity plugin + local MCP server, or Codex CLI setup:
thinkshift setup antigravity --provider gemini --local --install
thinkshift setup codex --provider openai

# 3. Or orchestrate Codex CLI / Antigravity directly as a ThinkShift backend:
thinkshift demo release-notes --provider codex --async`,
  mcp: `// Add ThinkShift as an isolated Lead Reviewer MCP server in Claude Code / Cursor:
{
  "mcpServers": {
    "thinkshift": {
      "command": "uvx",
      "args": [
        "--from", "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git@v0.5.0",
        "thinkshift", "mcp", "--provider", "gemini"
      ]
    }
  }
}`,
  local: `# DeepSeek (NONE/LOW/MED -> deepseek-flash, HIGH/MAX -> deepseek-v4-pro)
DEEPSEEK_API_KEY=... thinkshift demo release-notes --provider deepseek --async

# Local Ollama (zero API cost: qwen3:8b -> deepseek-r1:14b)
thinkshift demo release-notes --provider ollama --async`
};

let activePreset = "release-notes";
let diffMode = "split";

function esc(s) {
  return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}

function render() {
  const d = DATA[activePreset];
  const trace = d.trace;
  document.getElementById("presetSub").textContent = d.subtitle;
  const changed = d.items.filter(it => it.patched).length;
  document.getElementById("changeCount").textContent =
    t(changed + " of " + d.items.length + " changed · " + (d.items.length - changed) + " preserved",
      "共 " + d.items.length + " 项，修改 " + changed + " 项，保留 " + (d.items.length - changed) + " 项");
  document.getElementById("brief").textContent = d.global_invariants.join(" ");
  document.querySelectorAll("[data-preset]").forEach(b => b.setAttribute("aria-pressed", b.dataset.preset === activePreset));
  document.querySelectorAll("[data-diff]").forEach(b => b.setAttribute("aria-pressed", b.dataset.diff === diffMode));

  const kpis = [
    ["Status", trace.status.toUpperCase(), "ok"],
    ["Total Cost", `$${trace.total_usage.cost_usd.toFixed(4)}`, ""],
    ["Wall Latency", `${(trace.total_usage.latency_ms/1000).toFixed(1)}s`, ""],
    ["Thought Tokens", trace.total_usage.thought_tokens.toLocaleString(), ""],
  ];
  document.getElementById("kpiGrid").innerHTML = kpis.map(
    ([k,v,c]) => `<div class="kpi"><div class="k">${k}</div><div class="v ${c}">${v}</div></div>`
  ).join("");

  const wf = [];
  for (const s of trace.steps) {
    const effCls = s.escalated_from ? "esc" : (s.effort === "low" ? "low" : (s.effort === "medium" ? "med" : "high"));
    const effTxt = s.escalated_from
      ? `⚡ ${s.escalated_from.toUpperCase()} → ${s.effort.toUpperCase()}`
      : `${s.effort.toUpperCase()}${s.context_isolated ? " · ISO" : (s.stage_id === "beat_sheet" ? " · DIVERGE" : "")}`;
    const stCls = s.status === "rejected" ? "st-rej" : (s.status === "patched" ? "st-pat" : "st-ok");
    const totalTok = s.usage.input_tokens + s.usage.output_tokens + s.usage.thought_tokens;
    wf.push(
      `<tr>` +
      `<td><strong>${s.step_index}. ${esc(s.stage_id)}</strong><div style="font-size:11px;color:var(--muted)">${esc(s.role)} · ${esc(s.model)}</div></td>` +
      `<td><span class="pill ${effCls}">${effTxt}</span></td>` +
      `<td class="${stCls}">${esc(s.detail)}</td>` +
      `<td class="num">${totalTok.toLocaleString()}<div style="font-size:11px;color:var(--muted)">${s.usage.thought_tokens.toLocaleString()} th</div></td>` +
      `<td class="num">${(s.usage.latency_ms/1000).toFixed(1)}s</td>` +
      `<td class="num">$${s.usage.cost_usd.toFixed(4)}</td>` +
      `</tr>`
    );
    if (s.verdict && s.status === "rejected") {
      for (const iss of s.verdict.issues) {
        wf.push(
          `<tr class="issue-row"><td colspan="6">└─ <code>${esc(iss.target)}</code> <strong>[${esc(iss.rule)}]</strong> ${esc(iss.reason)}</td></tr>`
        );
      }
    }
  }
  document.getElementById("waterfallBody").innerHTML = wf.join("");
  document.getElementById("invList").innerHTML = d.global_invariants.map(x => `<div>• ${esc(x)}</div>`).join("");

  // Items diff
  const itemCards = d.items.map(it => {
    const tag = it.patched
      ? `<span class="item-tag fix">${t("CHANGED","已修改")}</span>`
      : `<span class="item-tag keep">${t("PRESERVED","保留")}</span>`;
    let body = "";
    const keys = Object.keys(it.after);
    for (const k of keys) {
      const label = k === "text" ? "" : "<strong>" + esc(k) + ":</strong> ";
      const bv = String(it.before[k]);
      const av = String(it.after[k]);
      if (diffMode === "before") {
        body += `<div class="kv">${label}${esc(bv)}</div>`;
      } else if (diffMode === "after" || !it.patched || bv === av) {
        body += `<div class="kv">${label}${esc(av)}</div>`;
      } else {
        body += `<div class="kv del">${label}${esc(bv)}</div>`;
        body += `<div class="kv add">${label}${esc(av)}</div>`;
      }
    }
    return `<div class="item-card ${it.patched ? "patched" : ""}"><div class="item-hdr"><code>${esc(it.label)}</code>${tag}</div>${body}</div>`;
  });
  document.getElementById("itemsGrid").innerHTML = itemCards.join("");

  // Benchmark bars
  const rows = d.benchmark.rows;
  const maxCost = Math.max(...rows.map(r => r.cost_usd), 0.0001);
  const highRow = rows.find(r => r.strategy === "all-high");
  document.getElementById("benchGrid").innerHTML = rows.map(r => {
    const pct = Math.max(4, Math.round((r.cost_usd / maxCost) * 100));
    const delta = (highRow && r.strategy !== "all-high")
      ? `${(((r.cost_usd - highRow.cost_usd) / highRow.cost_usd) * 100).toFixed(0)}% vs all-high`
      : "baseline";
    const win = r.strategy === "thinkshift";
    return `<div class="b-card ${win ? "win" : ""}">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong style="font-family:ui-monospace,Consolas,monospace;font-size:15px;">${r.strategy}</strong>
        <span class="${r.status === "PASS" ? "st-ok" : "st-rej"}">${r.status} · ${r.eval_score.toFixed(1)}/10</span>
      </div>
      <div style="font-size:12px;color:var(--muted);margin-top:6px;">Cost: <strong>$${r.cost_usd.toFixed(4)}</strong> (${delta}) · ${(r.latency_ms/1000).toFixed(1)}s</div>
      <div class="bar-track"><div class="bar-fill ${win ? "ok" : ""}" style="width:${pct}%"></div></div>
      <div style="font-size:11.5px;color:var(--muted);">Blockers: ${r.blockers_remaining} · Reworks: ${r.rework_rounds} · Thought tok: ${r.thought_tokens.toLocaleString()}</div>
    </div>`;
  }).join("");
}

document.querySelectorAll("[data-preset]").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("[data-preset]").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    activePreset = btn.dataset.preset;
    render();
  });
});
document.querySelectorAll("[data-diff]").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("[data-diff]").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    diffMode = btn.dataset.diff;
    render();
  });
});
document.querySelectorAll("[data-snippet]").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("[data-snippet]").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    document.querySelectorAll("[data-snippet]").forEach(b => b.setAttribute("aria-pressed", b === btn));
    document.getElementById("snippetBox").textContent = SNIPPETS[btn.dataset.snippet];
  });
});
const host = document.getElementById("host");
const quickCmd = document.getElementById("quickCmd");
const autoRoute = document.getElementById("autoRoute");
function updateCommand() {
  document.getElementById("autoOption").hidden = host.value !== "codex";
  if (host.value === "auto") {
    $("installHint").textContent = t(
      "Auto-detects installed hosts across 12 supported coding agents and installs the portable skill without editing global instructions. Add --dry-run to preview first.",
      "自动探测本机已安装的 12 款主流编码 Agent 并安装便携 Skill，不修改全局指令。可加 --dry-run 先预览。"
    );
    quickCmd.textContent = "uvx --from git+https://github.com/zh683/thinkshift@v0.6.0 thinkshift install";
    return;
  }
  $("installHint").textContent = host.value === "codex" && autoRoute.checked
    ? t("This adds a removable rule to AGENTS.md or its active override. Describe tasks normally in a new chat. Host permissions and usage limits apply.",
        "该命令会向 AGENTS.md 或当前生效的覆盖文件添加可移除的规则。新开对话后直接描述任务即可，仍受宿主权限和用量限制。")
    : t("Installs the skill only. Automatic selection and native delegation depend on the host. Normal host usage applies.",
        "仅安装 Skill。自动匹配和原生委派取决于宿主，照常消耗宿主额度。");
  const flags = host.value === "antigravity" ? " --skill-only" : host.value === "codex" && autoRoute.checked ? " --auto" : "";
  quickCmd.textContent = "uvx --from git+https://github.com/zh683/thinkshift@v0.6.0 thinkshift setup " + host.value + " --install" + flags;
}
host.addEventListener("change", updateCommand);
autoRoute.addEventListener("change", updateCommand);
updateCommand();

function copyButton(id, getText) {
  const button = document.getElementById(id);
  let reset;
  button.addEventListener("click", async () => {
    const text = getText();
    try {
      await navigator.clipboard.writeText(text);
      clearTimeout(reset);
      button.textContent = t("Copied!", "已复制");
      reset = setTimeout(() => { button.textContent = t(button.dataset.en,button.dataset.zh); }, 1400);
    } catch {
      window.prompt(t("Copy this text","请复制下面的内容"), text);
    }
  });
}
copyButton("copyCmd", () => quickCmd.textContent);
copyButton("copyPrompt", () => {
  const d = DATA[activePreset];
  return [
    "Use ThinkShift with native subagents at suitable reasoning efforts to check this draft. Report actual calls or explain any limitations. Fix only items that violate the rules and keep the rest verbatim.",
    "Rules", ...d.global_invariants, "Draft",
    JSON.stringify({[d.item_field]: d.items.map(it => it.before)}, null, 2)
  ].join("\n");
});

document.getElementById("snippetBox").textContent = SNIPPETS.yaml;
render();