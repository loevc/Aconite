"""固定样本只覆盖演示路径，练习策略通过钩子接入。"""

from dataclasses import dataclass, field
from typing import Callable


@dataclass(frozen=True)
class Event:
    tool: str
    value: str


@dataclass(frozen=True)
class Checkpoint:
    """仅用于可信内存中、下一轮决策前的快照。"""
    events: tuple[Event, ...]
    attempts: tuple[str, ...]
    used_steps: int
    original_limit: int


@dataclass
class Policies:
    decode: Callable | None = None
    allow: Callable | None = None
    repeat: Callable | None = None
    report: Callable | None = None
    window: Callable | None = None
    retry: Callable | None = None
    remaining: Callable[[Checkpoint, int], int] | None = None
    visible: Callable | None = None
    rank: Callable | None = None
    cite: Callable | None = None
    regressions: Callable | None = None
    ready: Callable | None = None
    validate: Callable | None = None
    blocked: Callable | None = None
    priority: Callable | None = None
    share: Callable | None = None
    assess: Callable | None = None
    review: Callable | None = None
    followup: Callable | None = None
    delivery: Callable | None = None
    frames: Callable | None = None
    assemble: Callable | None = None
    bound: Callable | None = None
    deadline: Callable | None = None
    pack: Callable | None = None
    expand: Callable | None = None
    permit: Callable | None = None
    audit: Callable | None = None
    append: Callable | None = None
    advance: Callable | None = None
    atomic: Callable | None = None
    restore: Callable | None = None
    delta: Callable | None = None
    enqueue: Callable | None = None
    claim: Callable | None = None
    ack: Callable | None = None
    receipt: Callable | None = None
    backoff: Callable | None = None
    correlate: Callable | None = None
    messages: Callable | None = None
    trim: Callable | None = None
    accept: Callable | None = None
    usage: Callable | None = None
    batch: Callable | None = None
    timed: Callable | None = None
    race: Callable | None = None
    shared: Callable | None = None
    envelope: Callable | None = None
    route: Callable | None = None
    match: Callable | None = None
    verdict: Callable | None = None
    consume: Callable | None = None
    quorum: Callable | None = None
    cosine: Callable | None = None
    fuse: Callable | None = None
    measure: Callable | None = None
    spans: Callable | None = None
    boost: Callable | None = None
    asof: Callable | None = None
    retract: Callable | None = None
    project: Callable | None = None
    refresh: Callable | None = None
    reconcile: Callable | None = None
    violations: Callable | None = None
    grounding: Callable | None = None
    reliability: Callable | None = None
    gate: Callable | None = None
    trip: Callable | None = None
    admit: Callable | None = None
    settle: Callable | None = None
    fallback: Callable | None = None
    narrow: Callable | None = None
    question: Callable | None = None
    revise: Callable | None = None
    clarify: Callable | None = None
    eligible: Callable | None = None
    shortlist: Callable | None = None
    balance: Callable | None = None
    reroute: Callable | None = None
    winner: Callable | None = None
    redelivery: Callable | None = None
    acquire: Callable | None = None
    recover: Callable | None = None
    pagechain: Callable | None = None
    paginate: Callable | None = None
    possible: Callable | None = None
    distinguish: Callable | None = None
    panel: Callable | None = None
    publish: Callable | None = None
    posterior: Callable | None = None
    risk: Callable | None = None
    worth: Callable | None = None
    origins: Callable | None = None
    cohort: Callable | None = None
    brier: Callable | None = None
    buckets: Callable | None = None
    selective: Callable | None = None
    evaluate: Callable | None = None
    target: Callable | None = None
    orchestrate: Callable | None = None
    arguments: Callable | None = None
    scope: Callable | None = None
    scanlogs: Callable | None = None
    absence: Callable | None = None
    coalesce: Callable | None = None
    distribute: Callable | None = None
    satisfied: Callable | None = None
    discrepancies: Callable | None = None
    expose: Callable | None = None
    aliases: Callable | None = None
    evidence: Callable | None = None
    leaks: Callable | None = None
    exclusive: Callable | None = None
    concurrency: Callable | None = None
    critical: Callable | None = None
    optimize: Callable | None = None
    heads: Callable | None = None
    fair: Callable | None = None
    tick: Callable | None = None
    queue_stats: Callable | None = None
    prune_queue: Callable | None = None
    publish_result: Callable | None = None
    replay_writes: Callable | None = None
    reconcile_cost: Callable | None = None
    batch_state: Callable | None = None
    retry_batch: Callable | None = None
    reuse_reads: Callable | None = None
    fill_reads: Callable | None = None
    disk_pair: Callable | None = None
    measure_change: Callable | None = None
    check_draft: Callable | None = None
    redraft: Callable | None = None
    remap_refs: Callable | None = None
    mutants: Callable | None = None
    transitions: Callable | None = None
    order_probe: Callable | None = None
    fingerprint: Callable | None = None
    shrink_trace: Callable | None = None
    shortest_trace: Callable | None = None
    review_key: Callable | None = None
    interleave: Callable | None = None
    stale_steps: Callable | None = None
    admit_write: Callable | None = None
    race_summary: Callable | None = None
    collect_slots: Callable | None = None
    preflight_calls: Callable | None = None
    fold_packets: Callable | None = None
    multi_turn: Callable | None = None
    packet_gaps: Callable | None = None
    repair_packets: Callable | None = None
    repair_plan: Callable | None = None
    revise_gaps: Callable | None = None
    settle_repair: Callable | None = None
    retry_missing: Callable | None = None
    packet_origins: Callable | None = None
    locate_quote: Callable | None = None
    quote_source: Callable | None = None
    report_claims: Callable | None = None
    derive_claims: Callable | None = None
    minimal_supports: Callable | None = None
    revise_claims: Callable | None = None
    residual_needs: Callable | None = None
    cover_path: Callable | None = None
    recheck_loop: Callable | None = None
    replay_probes: Callable | None = None
    reconcile_probe: Callable | None = None
    refresh_probes: Callable | None = None
    resume_probes: Callable | None = None
    schema_refs: Callable | None = None
    menu_score: Callable | None = None
    select_menu: Callable | None = None
    schema_drift: Callable | None = None
    screen_calls: Callable | None = None
    refresh_turn: Callable | None = None
    guarded_read: Callable | None = None
    read_snapshot: Callable | None = None
    deliver_snapshot: Callable | None = None
    sample_window: Callable | None = None
    latest_samples: Callable | None = None
    freshness_decision: Callable | None = None
    launch_window: Callable | None = None
    fallback_plan: Callable | None = None
    timed_report: Callable | None = None
    after_timeout: Callable | None = None
    chain_forecast: Callable | None = None
    robust_choice: Callable | None = None
    compatible_states: Callable | None = None
    paired_gain: Callable | None = None
    gain_review: Callable | None = None
    narrow_states: Callable | None = None
    archive_pages: Callable | None = None
    inspect_history: Callable | None = None
    trial_counts: Callable | None = None
    adjusted_lift: Callable | None = None
    rollout_gate: Callable | None = None
    apply_advice: Callable | None = None
    bind_session: Callable | None = None
    resume_call: Callable | None = None
    verify_disk: Callable | None = None
    disk_agent: Callable | None = None
    prior_disk: Callable | None = None
    used_range: Callable | None = None
    usage_change: Callable | None = None
    stable_tail: Callable | None = None
    growth_rates: Callable | None = None
    full_horizon: Callable | None = None
    disk_risk: Callable | None = None
    advance_alarm: Callable | None = None
    next_review: Callable | None = None
    due_timers: Callable | None = None
    missed_sample: Callable | None = None
    patrol_step: Callable | None = None
    collector_batches: Callable | None = None
    match_samples: Callable | None = None
    fleet_tick: Callable | None = None
    risk_inventory: Callable | None = None
    count_claim: Callable | None = None
    audit_proof: Callable | None = None
    reserve_write: Callable | None = None
    reachable_counts: Callable | None = None
    explain_counts: Callable | None = None
    plan_at: Callable | None = None
    scan_batch: Callable | None = None
    scan_decision: Callable | None = None
    restore_scan: Callable | None = None
    save_scan: Callable | None = None
    reconcile_scan: Callable | None = None
    debit_scan: Callable | None = None
    scan_attempt: Callable | None = None
    audit_attempts: Callable | None = None
    grant_epochs: Callable | None = None
    usable_notes: Callable | None = None
    reply_inputs: Callable | None = None
    flight_actions: Callable | None = None
    join_response: Callable | None = None
    release_keys: Callable | None = None
    event_blocks: Callable | None = None
    assemble_calls: Callable | None = None
    admit_proposals: Callable | None = None
    settle_receipts: Callable | None = None
    pack_receipts: Callable | None = None
    verify_digest: Callable | None = None
    citation_issues: Callable | None = None
    patch_citations: Callable | None = None
    repair_action: Callable | None = None
    pair_trials: Callable | None = None
    replay_effect: Callable | None = None
    repair_sensitivity: Callable | None = None
    repair_allowance: Callable | None = None
    delivery_plan: Callable | None = None
    memory_heads: Callable | None = None
    memory_hits: Callable | None = None
    attach_memory: Callable | None = None
    advance_index: Callable | None = None
    prune_memory: Callable | None = None
    install_summary: Callable | None = None
    load_hits: Callable | None = None
    refill_hits: Callable | None = None
    snapshot_lookup: Callable | None = None
    lookup_budget: Callable | None = None
    resolve_preferences: Callable | None = None
    edit_session_rules: Callable | None = None
    preference_impact: Callable | None = None
    preference_undo: Callable | None = None
    preference_versions: Callable | None = None
    stale_undo_slots: Callable | None = None
    commit_undo: Callable | None = None
    undo_outcome: Callable | None = None
    record_undo: Callable | None = None
    localize_report: Callable | None = None
    fit_report: Callable | None = None
    paginate_report: Callable | None = None
    plan_delivery: Callable | None = None
    resume_delivery: Callable | None = None
    reconcile_replies: Callable | None = None
    reply_gaps: Callable | None = None
    plan_refill: Callable | None = None
    inspect_refill: Callable | None = None
    collect_refills: Callable | None = None
    deliver_pages: Callable | None = None
    locate_page: Callable | None = None
    resume_pages: Callable | None = None
    receive_page: Callable | None = None
    publish_report: Callable | None = None
    read_report: Callable | None = None
    choose_bookmark: Callable | None = None
    menu_fields: Callable | None = None
    resolve_menu_pick: Callable | None = None
    parse_menu_reply: Callable | None = None
    advance_menu: Callable | None = None
    restore_menu: Callable | None = None
    append_menu: Callable | None = None
    retry_menu: Callable | None = None
    enqueue_read: Callable | None = None
    deliver_read: Callable | None = None
    guard_read: Callable | None = None
    accept_read: Callable | None = None
    open_read: Callable | None = None
    verify_lines: Callable | None = None
    weigh_reports: Callable | None = None
    plan_evidence: Callable | None = None
    run_evidence: Callable | None = None
    reconcile_evidence: Callable | None = None
    retry_evidence: Callable | None = None
    reserve_evidence: Callable | None = None
    schedule_evidence: Callable | None = None
    replay_evidence: Callable | None = None
    claim_evidence: Callable | None = None
    settle_evidence: Callable | None = None
    poll_evidence: Callable | None = None
    defer_evidence: Callable | None = None
    lease_wakeup: Callable | None = None
    fence_wakeup: Callable | None = None
    renew_wakeup: Callable | None = None
    watch_wakeup: Callable | None = None
    scope_query: Callable | None = None
    admit_query: Callable | None = None
    dispatch_queries: Callable | None = None
    collect_queries: Callable | None = None
    finish_queries: Callable | None = None
    reconcile_commit: Callable | None = None
    recover_reply: Callable | None = None
    promote_staged: Callable | None = None
    stage_reply: Callable | None = None
    record_ruling: Callable | None = None
    apply_ruling: Callable | None = None
    project_ruling: Callable | None = None
    remap_verdict: Callable | None = None
    refresh_answer: Callable | None = None
    display_answer: Callable | None = None
    audience_answer: Callable | None = None
    fill_answer: Callable | None = None
    claim_generation: Callable | None = None
    seal_generation: Callable | None = None
    serve_answer: Callable | None = None
    await_answer: Callable | None = None
    durable_wait: Callable | None = None
    poll_subscriptions: Callable | None = None
    rotate_subscriptions: Callable | None = None
    rebase_cursor: Callable | None = None
    plan_sweep: Callable | None = None
    sweep_step: Callable | None = None
    deliver_notices: Callable | None = None
    accept_notice: Callable | None = None
    execute_notice: Callable | None = None
    tick_notices: Callable | None = None
    restore_notices: Callable | None = None
    save_notices: Callable | None = None
    publish_schedule: Callable | None = None
    schedule_cycle: Callable | None = None
    select_prefix: Callable | None = None
    budget_prefill: Callable | None = None
    launch_prefill: Callable | None = None
    drain_tokens: Callable | None = None
    meter_stream: Callable | None = None
    reconcile_usage: Callable | None = None
    post_usage: Callable | None = None
    audit_usage: Callable | None = None
    disclose_usage: Callable | None = None
    deliver_report: Callable | None = None
    resolve_delivery: Callable | None = None
    assemble_receipts: Callable | None = None
    plan_receipt_gaps: Callable | None = None
    accept_receipt_page: Callable | None = None
    schedule_receipt_scan: Callable | None = None
    reserve_receipt_batch: Callable | None = None
    claim_receipt_batch: Callable | None = None
    reconcile_receipt_commit: Callable | None = None
    select_receipt_dispatch: Callable | None = None
    run_receipt_batch: Callable | None = None
    normalize_latency: Callable | None = None
    locate_percentile: Callable | None = None
    check_latency_target: Callable | None = None
    merge_latency_shards: Callable | None = None
    bound_latency_target: Callable | None = None
    plan_latency_probes: Callable | None = None
    refine_latency_window: Callable | None = None
    execute_latency_plan: Callable | None = None
    audit_latency_claim: Callable | None = None
    revise_latency_claim: Callable | None = None
    measure_checkout: Callable | None = None
    pool_timeline: Callable | None = None
    pool_incidents: Callable | None = None
    rank_pool_holders: Callable | None = None
    trace_holder_activity: Callable | None = None
    verify_holder_waits: Callable | None = None
    bound_wait_coverage: Callable | None = None
    investigate_waits: Callable | None = None
    cite_wait_verdict: Callable | None = None
    release_pool_report: Callable | None = None
    bound_window_overlap: Callable | None = None
    match_query_span: Callable | None = None
    reconcile_query_shifts: Callable | None = None
    merge_candidates: Callable | None = None
    intersect_domains: Callable | None = None
    find_congestion: Callable | None = None
    bound_congestion: Callable | None = None
    classify_coverage: Callable | None = None
    verify_contrast: Callable | None = None
    choose_probe_cut: Callable | None = None
    apply_probe_receipts: Callable | None = None
    audit_refinement: Callable | None = None
    compile_joint_claim: Callable | None = None
    gate_release: Callable | None = None
    estimate_slow_share: Callable | None = None
    most_influential_call: Callable | None = None
    effective_sample_size: Callable | None = None
    bound_slow_share: Callable | None = None
    classify_shared_sampling: Callable | None = None
    flip_sampling_alert: Callable | None = None
    audit_sampling_flip: Callable | None = None
    plan_sampling_reads: Callable | None = None
    supported_sampling_ranges: Callable | None = None
    witness_sampling_snapshot: Callable | None = None
    independent_witness_count: Callable | None = None
    verify_witness_certificate: Callable | None = None
    repair_witness_path: Callable | None = None
    apply_witness_repair: Callable | None = None
    reconcile_repair_timeout: Callable | None = None
    summarize_witness_repair: Callable | None = None
    consistent_prefixes: Callable | None = None
    plan_prefix_fetch: Callable | None = None
    explain_prefix_gap: Callable | None = None
    select_recovery_targets: Callable | None = None
    schedule_prefix_replay: Callable | None = None
    seal_replay_round: Callable | None = None
    pending_replay_spans: Callable | None = None
    next_replay_wakeup: Callable | None = None
    filter_replay_timers: Callable | None = None
    decide_replay_action: Callable | None = None
    assemble_replay_snapshot: Callable | None = None
    reserve_replay_dispatch: Callable | None = None
    recover_replay_outbox: Callable | None = None
    apply_replay_delivery: Callable | None = None
    commit_replay_delivery: Callable | None = None
    fence_replay_restore: Callable | None = None
    publish_replay_restore: Callable | None = None
    resolve_restore_receipt: Callable | None = None
    advance_restore_watermark: Callable | None = None
    plan_restore_refill: Callable | None = None
    schedule_restore_credit: Callable | None = None
    share_restore_credit: Callable | None = None
    commit_restore_grant: Callable | None = None
    finish_restore_grant: Callable | None = None
    scan_pending_grants: Callable | None = None
    claim_pending_grant: Callable | None = None
    acknowledge_grant: Callable | None = None
    audit_grant_evidence: Callable | None = None
    grant_audit_view: Callable | None = None
    gate_audit_pressure: Callable | None = None
    detach_audit_report: Callable | None = None
    spool_audit_report: Callable | None = None
    require_audit_consumption: Callable | None = None
    compare_audit_findings: Callable | None = None
    parse_audit_findings: Callable | None = None
    repair_audit_findings: Callable | None = None
    review_audit_revision: Callable | None = None
    rebase_audit_diffs: Callable | None = None
    merge_audit_drafts: Callable | None = None
    revalidate_audit_choices: Callable | None = None
    trace_choice_history: Callable | None = None
    read_history_suffix: Callable | None = None
    read_revision_page: Callable | None = None
    chunk_revisions: Callable | None = None
    resume_revision: Callable | None = None
    install_revision_trigger: Callable | None = None
    probe_revision_batch: Callable | None = None
    plan_revision_probes: Callable | None = None
    run_revision_probes: Callable | None = None
    transfer_probe_evidence: Callable | None = None
    reconcile_probe_reports: Callable | None = None
    ground_probe_reports: Callable | None = None
    select_review_sources: Callable | None = None
    rank_review_sources: Callable | None = None
    race_review_sources: Callable | None = None
    drain_review_cancellations: Callable | None = None
    route_review_receipts: Callable | None = None
    schedule_receipt_waiters: Callable | None = None
    resume_receipt_poll: Callable | None = None
    await_receipt_signal: Callable | None = None
    read_receipt_ring: Callable | None = None
    bridge_receipt_gap: Callable | None = None
    decode_receipt_block: Callable | None = None
    locate_receipt_blocks: Callable | None = None
    pin_receipt_archive: Callable | None = None
    stream_receipt_archive: Callable | None = None
    merge_receipt_streams: Callable | None = None
    plan_receipt_merges: Callable | None = None
    execute_receipt_merges: Callable | None = None
    sweep_receipt_blocks: Callable | None = None
    remove_idle_receipt: Callable | None = None
    pin_receipt_batch: Callable | None = None
    plan_receipt_unpins: Callable | None = None
    defer_receipt_unpins: Callable | None = None
    choose_receipt_grace: Callable | None = None
    backtest_receipt_grace: Callable | None = None
    find_receipt_overrun: Callable | None = None
    attribute_receipt_overrun: Callable | None = None
    probe_receipt_leader: Callable | None = None
    diagnose_receipt_cost: Callable | None = None
    verify_receipt_claims: Callable | None = None
    refine_receipt_claims: Callable | None = None
    assemble_receipt_shards: Callable | None = None
    validate_receipt_routes: Callable | None = None
    diff_receipt_routes: Callable | None = None
    bound_receipt_moves: Callable | None = None
    verify_receipt_layout: Callable | None = None
    build_receipt_layout: Callable | None = None
    count_receipt_layouts: Callable | None = None
    size_receipt_capacity: Callable | None = None
    test_receipt_risk: Callable | None = None
    audit_receipt_stops: Callable | None = None
    calibrate_receipt_stops: Callable | None = None
    evaluate_receipt_shift: Callable | None = None
    mix_receipt_shifts: Callable | None = None
    decompose_receipt_delay: Callable | None = None
    round_receipt_effects: Callable | None = None
    select_receipt_precision: Callable | None = None
    explain_receipt_precision: Callable | None = None
    verify_receipt_explanation: Callable | None = None
    read_stable_receipt: Callable | None = None
    join_receipt_reviews: Callable | None = None
    trace_receipt_conflict: Callable | None = None
    locate_receipt_omission: Callable | None = None
    audit_receipt_steps: Callable | None = None
    plan_receipt_samples: Callable | None = None
    bound_receipt_outages: Callable | None = None
    replay_receipt_outage: Callable | None = None
    find_receipt_suspects: Callable | None = None
    choose_receipt_referee: Callable | None = None
    check_receipt_lineage: Callable | None = None
    track_receipt_groups: Callable | None = None
    receipt_lapses: Callable | None = None
    measure_receipt_exposure: Callable | None = None
    bound_receipt_exposure: Callable | None = None
    possible_receipt_peaks: Callable | None = None
    weight_receipt_peaks: Callable | None = None
    find_receipt_gap: Callable | None = None
    bound_partial_peaks: Callable | None = None
    rank_missing_peaks: Callable | None = None
    stop_peak_review: Callable | None = None
    witness_pending_peaks: Callable | None = None
    required_peak_outcomes: Callable | None = None
    reduce_peak_conflict: Callable | None = None
    plan_peak_rechecks: Callable | None = None
    verify_peak_cost: Callable | None = None
    reprice_peak_proof: Callable | None = None
    rescale_peak_proof: Callable | None = None
    rebalance_peak_proof: Callable | None = None
    recover_peak_plan: Callable | None = None
    classify_peak_reviews: Callable | None = None
    constrain_peak_plan: Callable | None = None
    explain_peak_conflict: Callable | None = None
    suggest_peak_relief: Callable | None = None
    rank_peak_relief: Callable | None = None
    meter_peak_trials: Callable | None = None
    replay_peak_trials: Callable | None = None
    record_peak_trials: Callable | None = None
    extend_peak_history: Callable | None = None
    intern_peak_trials: Callable | None = None
    expand_peak_trials: Callable | None = None
    relocate_peak_trials: Callable | None = None
    splice_peak_trials: Callable | None = None
    stage_peak_trials: Callable | None = None
    triage_peak_failure: Callable | None = None
    limit_peak_retries: Callable | None = None
    forecast_peak_retries: Callable | None = None
    plan_peak_bursts: Callable | None = None
    assign_peak_bursts: Callable | None = None
    peak_overload: Callable | None = None
    pack_peak_deficits: Callable | None = None
    verify_peak_schedule: Callable | None = None
    marginal_peak_slots: Callable | None = None
    joint_peak_slots: Callable | None = None
    rollout_peak_slots: Callable | None = None
    buffer_peak_slots: Callable | None = None
    release_peak_slots: Callable | None = None
    guard_peak_releases: Callable | None = None
    plan_release_marks: Callable | None = None
    stress_release_marks: Callable | None = None
    release_tolerance: Callable | None = None
    harden_release_marks: Callable | None = None
    price_release_barriers: Callable | None = None
    count_release_plans: Callable | None = None
    classify_release_marks: Callable | None = None
    quote_withdrawals: Callable | None = None
    withdraw_quote_ranges: Callable | None = None
    critical_quote_ranges: Callable | None = None
    verify_quote_frontier: Callable | None = None
    index_quote_risks: Callable | None = None
    reassess_quote_risk: Callable | None = None
    probe_quote_chain: Callable | None = None
    resume_quote_chain: Callable | None = None
    reconcile_quote_intent: Callable | None = None
    commit_quote_recovery: Callable | None = None
    resolve_quote_commit: Callable | None = None
    corroborate_quote_audit: Callable | None = None
    infer_quote_outcome: Callable | None = None
    explain_quote_outcome: Callable | None = None
    rebind_quote_citations: Callable | None = None
    plan_citation_pages: Callable | None = None
    dispatch_citation_pages: Callable | None = None
    collect_citation_pages: Callable | None = None
    trace_citation_gaps: Callable | None = None
    prioritize_citation_pages: Callable | None = None
    hedge_citation_pages: Callable | None = None
    guarantee_citation_claims: Callable | None = None
    minimum_ticket_cut: Callable | None = None
    propagate_claim_cuts: Callable | None = None
    scope_claim_report: Callable | None = None
    diff_claim_reports: Callable | None = None
    plan_claim_waves: Callable | None = None
    run_claim_waves: Callable | None = None
    explain_skipped_claims: Callable | None = None
    resume_claim_reviews: Callable | None = None
    query_claim_state: Callable | None = None
    find_claim_window: Callable | None = None
    locate_claim_clash: Callable | None = None
    plan_claim_recheck: Callable | None = None
    screen_claim_pages: Callable | None = None
    read_claim_pages: Callable | None = None
    merge_claim_states: Callable | None = None
    replay_claim_history: Callable | None = None
    check_claim_freshness: Callable | None = None
    decide_diagnosis: Callable | None = None
    replay_receipt_withdrawals: Callable | None = None


class SelectionStopped(Exception):
    """没有可执行动作时中止调度，保留已采集的观察。"""


class InvalidTurn(ValueError):
    """模型回合不可用，不得提交其中的动作。"""


@dataclass(frozen=True)
class Audit:
    step: int
    tool: str
    phase: str


@dataclass
class Run:
    events: list[Event] = field(default_factory=list)
    attempts: list[str] = field(default_factory=list)
    result: str = "步数耗尽"
    steps: int = 0
    failed: list[str] = field(default_factory=list)
    skipped: tuple[str, ...] = ()
    audit: list[Audit] = field(default_factory=list)


SAMPLES = {"status": "stopped", "logs": "no space", "disk": "100%"}
SCRIPT = {
    None: ('{"tool":"status"}', "status"),
    Event("status", "stopped"): ('{"tool":"logs"}', "logs"),
    Event("logs", "no space"): ('{"tool":"disk"}', "disk"),
    Event("disk", "100%"): ('{"finish":true}', None),
}


def run(policy: Policies, *, decide=None, select=None, on_failure=None, guard=None, failures=None, limit=6,
        checkpoint: Checkpoint | None = None) -> Run:
    """decide 从模型视图生成文本。select 从完整历史选择已结构化动作。"""
    if select is not None and decide is not None:
        raise ValueError("只能使用一个决策来源")
    if checkpoint is None:
        state = Run()
        budget = limit
    else:
        if policy.remaining is None:
            raise ValueError("恢复需要 LAB-07")
        budget = policy.remaining(checkpoint, limit)
        if type(budget) is not int or not 0 <= budget <= limit:
            raise ValueError("恢复策略返回无效步数")
        state = Run(list(checkpoint.events), list(checkpoint.attempts),
                    steps=checkpoint.used_steps)
    pending = dict(failures or {})
    for _ in range(budget):
        state.steps += 1
        history = tuple(state.events)
        if select is not None:
            try:
                tool = select(history)
            except SelectionStopped as stop:
                state.result = str(stop)
                break
        else:
            view = policy.window(history, 2) if policy.window else history
            if decide is None:
                pair = SCRIPT.get(view[-1] if view else None)
                if pair is None:
                    state.result = "无匹配脚本"
                    break
                raw, tool = pair
            else:
                if not policy.decode:
                    raise ValueError("自定义决策需要解码器")
                try:
                    raw = decide(view)
                except InvalidTurn:
                    state.result = "模型回合无效"
                    break
            if policy.decode:
                try:
                    tool = policy.decode(raw)
                except ValueError:
                    state.result = "决策无效"
                    break
        if tool is None:
            if state.failed:
                state.result = "计划未完整执行"
            else:
                state.result = policy.report(history) if policy.report else "脚本结束"
            break
        if policy.allow and not policy.allow(tool, frozenset(SAMPLES)):
            state.result = "策略拒绝"
            break
        if type(tool) is not str or tool not in SAMPLES:
            state.result = "无此模拟工具"
            break
        if policy.repeat and policy.repeat(tuple(state.attempts), tool, 2):
            state.result = "重复调用"
            break
        if guard is not None:
            state.audit.append(Audit(state.steps, tool, "check"))
            if guard(tool, state.steps) is not True:
                state.audit.append(Audit(state.steps, tool, "denied"))
                state.result = "执行授权拒绝"
                break
            state.audit.append(Audit(state.steps, tool, "dispatch"))
        state.attempts.append(tool)
        error = pending.pop(tool, None)
        if guard is not None:
            state.audit.append(Audit(state.steps, tool, "failure" if error else "success"))
        if error:
            if policy.retry and policy.retry(error, state.attempts.count(tool), 2):
                continue
            state.failed.append(tool)
            if on_failure is not None:
                state.skipped = on_failure(frozenset(state.failed))
                continue
            state.result = "工具失败"
            break
        state.events.append(Event(tool, SAMPLES[tool]))
    return state
